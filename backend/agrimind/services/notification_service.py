"""Unified Notification Center, Alert Digest, and Cross-Module Sync service."""

from datetime import datetime, timezone
import re

from agrimind.common.constants import (
    DIGEST_FREQUENCIES,
    NOTIFICATION_CATEGORIES,
    NOTIFICATION_CHANNELS,
    NOTIFICATION_SEVERITIES,
)
from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.disease_intelligence import DiseaseOutbreakAlert
from agrimind.models.farm import Farm
from agrimind.models.inventory import FertilizerInventoryItem, SeedInventoryItem
from agrimind.models.iot import IotSensorReading
from agrimind.models.logistics_alerts import ColdChainAlert
from agrimind.models.notifications import Notification, NotificationPreference
from agrimind.models.weather import WeatherAdvisory
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService

SEVERITY_RANK = {"info": 1, "warning": 2, "critical": 3}
HHMM_PATTERN = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")


class NotificationService:
    """Manages per-user operational alerts, preferences, quiet hours, and cross-module sync."""

    @staticmethod
    def _ensure_preference(user_id: int) -> NotificationPreference:
        pref = NotificationPreference.query.filter_by(user_id=user_id).first()
        if not pref:
            pref = NotificationPreference(
                user_id=user_id,
                in_app_enabled=True,
                email_digest_enabled=True,
                sms_critical_enabled=False,
                min_severity="info",
                digest_frequency="daily",
                muted_categories_json=[],
            )
            db.session.add(pref)
            db.session.flush()
        return pref

    @staticmethod
    def _accessible_farm_ids(user) -> list[int] | None:
        return IotService._accessible_farm_ids(user)

    @staticmethod
    def _is_in_quiet_hours(pref: NotificationPreference, now_hhmm: str | None = None) -> bool:
        if not pref.quiet_hours_start or not pref.quiet_hours_end:
            return False
        current = now_hhmm or datetime.now(timezone.utc).strftime("%H:%M")
        start = pref.quiet_hours_start
        end = pref.quiet_hours_end
        if start == end:
            return False
        if start < end:
            return start <= current < end
        return current >= start or current < end

    @staticmethod
    def _resolve_delivery(pref: NotificationPreference, category: str, severity: str, requested_channel: str) -> tuple[bool, str, dict]:
        muted = set(pref.muted_categories_json or [])
        if category in muted and severity != "critical":
            return False, requested_channel, {"suppressed_reason": "muted_category"}
        min_rank = SEVERITY_RANK.get(pref.min_severity, 1)
        cur_rank = SEVERITY_RANK.get(severity, 1)
        if cur_rank < min_rank and severity != "critical":
            return False, requested_channel, {"suppressed_reason": "below_min_severity"}
        if severity != "critical" and NotificationService._is_in_quiet_hours(pref):
            return True, "digest", {"deferred_by_quiet_hours": True}
        return True, requested_channel, {}

    @staticmethod
    def get_preferences(user) -> dict:
        pref = NotificationService._ensure_preference(user.id)
        db.session.commit()
        data = pref.to_dict()
        data["currently_in_quiet_hours"] = NotificationService._is_in_quiet_hours(pref)
        return data

    @staticmethod
    def update_preferences(user, payload: dict) -> dict:
        pref = NotificationService._ensure_preference(user.id)
        if "in_app_enabled" in payload:
            pref.in_app_enabled = bool(payload["in_app_enabled"])
        if "email_digest_enabled" in payload:
            pref.email_digest_enabled = bool(payload["email_digest_enabled"])
        if "sms_critical_enabled" in payload:
            pref.sms_critical_enabled = bool(payload["sms_critical_enabled"])
        if "min_severity" in payload:
            sev = str(payload["min_severity"]).strip().lower()
            if sev not in NOTIFICATION_SEVERITIES:
                raise ApiError(f"Invalid min_severity '{sev}'.", status_code=400, code="VALIDATION_ERROR")
            pref.min_severity = sev
        if "digest_frequency" in payload:
            freq = str(payload["digest_frequency"]).strip().lower()
            if freq not in DIGEST_FREQUENCIES:
                raise ApiError(f"Invalid digest_frequency '{freq}'.", status_code=400, code="VALIDATION_ERROR")
            pref.digest_frequency = freq
        for field_name in ("quiet_hours_start", "quiet_hours_end"):
            if field_name in payload:
                val = payload[field_name]
                if val in (None, ""):
                    setattr(pref, field_name, None)
                else:
                    text = str(val).strip()
                    if not HHMM_PATTERN.match(text):
                        raise ApiError(f"{field_name} must use HH:MM 24-hour format.", status_code=400, code="VALIDATION_ERROR")
                    setattr(pref, field_name, text)
        if "muted_categories" in payload:
            cats = payload["muted_categories"] or []
            if not isinstance(cats, list):
                raise ApiError("muted_categories must be a list.", status_code=400, code="VALIDATION_ERROR")
            cleaned = []
            for item in cats:
                c = str(item).strip().lower()
                if c not in NOTIFICATION_CATEGORIES:
                    raise ApiError(f"Unknown category '{c}'.", status_code=400, code="VALIDATION_ERROR")
                if c not in cleaned:
                    cleaned.append(c)
            pref.muted_categories_json = cleaned

        AuditService.log(
            "notifications.preferences_updated",
            "notification_preference",
            entity_id=str(pref.id),
            actor=user,
            details={"min_severity": pref.min_severity, "digest_frequency": pref.digest_frequency},
        )
        db.session.commit()
        data = pref.to_dict()
        data["currently_in_quiet_hours"] = NotificationService._is_in_quiet_hours(pref)
        return data

    @staticmethod
    def list_notifications(user, filters: dict, page: int, per_page: int) -> dict:
        query = Notification.query.filter_by(user_id=user.id, is_archived=False)
        if filters.get("category"):
            query = query.filter(Notification.category == str(filters["category"]).strip().lower())
        if filters.get("severity"):
            query = query.filter(Notification.severity == str(filters["severity"]).strip().lower())
        if str(filters.get("unread_only", "")).lower() in ("true", "1", "yes"):
            query = query.filter(Notification.is_read.is_(False))
        if filters.get("farm_id"):
            query = query.filter(Notification.farm_id == int(filters["farm_id"]))

        query = query.order_by(Notification.is_read.asc(), Notification.created_at.desc(), Notification.id.desc())
        result = paginate_query(query, lambda item: item.to_dict(), page, per_page)
        result["unread_summary"] = NotificationService.unread_summary(user)
        return result

    @staticmethod
    def unread_summary(user) -> dict:
        unread = Notification.query.filter_by(user_id=user.id, is_archived=False, is_read=False).all()
        by_category: dict[str, int] = {}
        critical = 0
        warning = 0
        for row in unread:
            by_category[row.category] = by_category.get(row.category, 0) + 1
            if row.severity == "critical":
                critical += 1
            elif row.severity == "warning":
                warning += 1
        return {
            "unread_count": len(unread),
            "critical_unread": critical,
            "warning_unread": warning,
            "by_category": by_category,
            "latest": [item.to_dict() for item in unread[:5]],
        }

    @staticmethod
    def create_notification(user, payload: dict) -> dict:
        title = str(payload.get("title") or "").strip()
        message = str(payload.get("message") or "").strip()
        if not title or not message:
            raise ApiError("title and message are required.", status_code=400, code="VALIDATION_ERROR")

        category = str(payload.get("category") or "system").strip().lower()
        if category not in NOTIFICATION_CATEGORIES:
            raise ApiError(f"Unsupported category '{category}'.", status_code=400, code="VALIDATION_ERROR")
        severity = str(payload.get("severity") or "info").strip().lower()
        if severity not in NOTIFICATION_SEVERITIES:
            raise ApiError(f"Unsupported severity '{severity}'.", status_code=400, code="VALIDATION_ERROR")
        channel = str(payload.get("channel") or "in_app").strip().lower()
        if channel not in NOTIFICATION_CHANNELS:
            raise ApiError(f"Unsupported channel '{channel}'.", status_code=400, code="VALIDATION_ERROR")

        farm_id = payload.get("farm_id")
        if farm_id is not None:
            farm = Farm.query.get(int(farm_id))
            if not farm:
                raise ApiError("Referenced farm not found.", status_code=404, code="NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            farm_id = farm.id

        dedup_key = str(payload.get("dedup_key") or "").strip() or None
        if dedup_key:
            existing = Notification.query.filter_by(user_id=user.id, dedup_key=dedup_key, is_archived=False).first()
            if existing:
                return existing.to_dict()

        pref = NotificationService._ensure_preference(user.id)
        should_deliver, resolved_channel, extra_meta = NotificationService._resolve_delivery(
            pref, category, severity, channel
        )
        if not should_deliver:
            raise ApiError(
                f"Notification suppressed by user preference ({extra_meta.get('suppressed_reason')}).",
                status_code=409,
                code="NOTIFICATION_SUPPRESSED",
            )

        merged_meta = dict(payload.get("metadata") or {})
        merged_meta.update(extra_meta)
        note = Notification(
            user_id=user.id,
            farm_id=farm_id,
            category=category,
            severity=severity,
            title=title[:180],
            message=message,
            action_url=str(payload.get("action_url") or "")[:240] or None,
            source_entity_type=str(payload.get("source_entity_type") or "")[:60] or None,
            source_entity_id=payload.get("source_entity_id"),
            dedup_key=dedup_key,
            channel=resolved_channel,
            is_read=False,
            is_archived=False,
            metadata_json=merged_meta,
        )
        db.session.add(note)
        db.session.flush()
        AuditService.log(
            "notifications.created",
            "notification",
            entity_id=str(note.id),
            actor=user,
            details={"category": category, "severity": severity, "channel": resolved_channel},
        )
        db.session.commit()
        return note.to_dict()

    @staticmethod
    def _insert_if_new(
        user_id: int,
        pref: NotificationPreference,
        *,
        dedup_key: str,
        category: str,
        severity: str,
        title: str,
        message: str,
        action_url: str,
        source_entity_type: str,
        source_entity_id: int,
        farm_id: int | None = None,
    ) -> bool:
        exists = Notification.query.filter_by(user_id=user_id, dedup_key=dedup_key).first()
        if exists:
            return False
        should_deliver, resolved_channel, extra_meta = NotificationService._resolve_delivery(
            pref, category, severity, "in_app"
        )
        if not should_deliver:
            return False
        db.session.add(
            Notification(
                user_id=user_id,
                farm_id=farm_id,
                category=category,
                severity=severity,
                title=title[:180],
                message=message,
                action_url=action_url,
                source_entity_type=source_entity_type,
                source_entity_id=source_entity_id,
                dedup_key=dedup_key,
                channel=resolved_channel,
                is_read=False,
                is_archived=False,
                metadata_json={"synced": True, **extra_meta},
            )
        )
        return True

    @staticmethod
    def sync_cross_module_alerts(user) -> dict:
        """Scan active Weather, Disease, Cold Chain, IoT Anomaly & Low Inventory alerts idempotently."""
        pref = NotificationService._ensure_preference(user.id)
        accessible_farms = NotificationService._accessible_farm_ids(user)
        created_by_source = {"weather": 0, "disease": 0, "cold_chain": 0, "inventory": 0, "iot": 0}

        # 1. Active Weather Advisories
        wq = WeatherAdvisory.query.filter_by(status="active")
        if accessible_farms is not None:
            wq = wq.filter(WeatherAdvisory.farm_id.in_(accessible_farms)) if accessible_farms else wq.filter(False)
        for adv in wq.order_by(WeatherAdvisory.id.desc()).limit(25).all():
            sev = adv.severity if adv.severity in NOTIFICATION_SEVERITIES else "warning"
            if NotificationService._insert_if_new(
                user.id,
                pref,
                dedup_key=f"weather-advisory-{adv.id}",
                category="weather",
                severity=sev,
                title=f"Weather Advisory: {adv.headline}",
                message=adv.recommended_action,
                action_url="/weather",
                source_entity_type="WeatherAdvisory",
                source_entity_id=adv.id,
                farm_id=adv.farm_id,
            ):
                created_by_source["weather"] += 1

        # 2. Active Disease Outbreak Alerts
        dq = DiseaseOutbreakAlert.query.filter_by(status="active")
        if accessible_farms is not None:
            dq = (
                dq.filter((DiseaseOutbreakAlert.farm_id.in_(accessible_farms)) | (DiseaseOutbreakAlert.farm_id.is_(None)))
                if accessible_farms
                else dq.filter(DiseaseOutbreakAlert.farm_id.is_(None))
            )
        for ob in dq.order_by(DiseaseOutbreakAlert.id.desc()).limit(25).all():
            sev = "critical" if ob.severity_tier in ("severe", "critical") else "warning"
            if NotificationService._insert_if_new(
                user.id,
                pref,
                dedup_key=f"disease-outbreak-{ob.id}",
                category="disease",
                severity=sev,
                title=f"Outbreak Radar: {ob.disease_name} on {ob.crop_name} ({ob.district})",
                message=ob.advisory_summary,
                action_url="/ai/disease-outbreaks",
                source_entity_type="DiseaseOutbreakAlert",
                source_entity_id=ob.id,
                farm_id=ob.farm_id,
            ):
                created_by_source["disease"] += 1

        # 3. Open Cold Chain Excursion Alerts
        for cc in ColdChainAlert.query.filter_by(status="open").order_by(ColdChainAlert.id.desc()).limit(20).all():
            sev = cc.severity if cc.severity in NOTIFICATION_SEVERITIES else "warning"
            if NotificationService._insert_if_new(
                user.id,
                pref,
                dedup_key=f"cold-chain-alert-{cc.id}",
                category="cold_chain",
                severity=sev,
                title=f"Cold-Chain Excursion on Shipment #{cc.shipment_id}",
                message=f"Recorded {float(cc.recorded_temp_c):.1f}C vs target {float(cc.target_temp_c):.1f}C.",
                action_url="/logistics",
                source_entity_type="ColdChainAlert",
                source_entity_id=cc.id,
            ):
                created_by_source["cold_chain"] += 1

        # 4. Low Seed & Fertilizer Inventory
        sq = SeedInventoryItem.query.filter(SeedInventoryItem.quantity_on_hand <= SeedInventoryItem.reorder_level)
        fq = FertilizerInventoryItem.query.filter(
            FertilizerInventoryItem.quantity_on_hand <= FertilizerInventoryItem.reorder_level
        )
        if accessible_farms is not None:
            sq = sq.filter(SeedInventoryItem.farm_id.in_(accessible_farms)) if accessible_farms else sq.filter(False)
            fq = (
                fq.filter(FertilizerInventoryItem.farm_id.in_(accessible_farms))
                if accessible_farms
                else fq.filter(False)
            )
        for seed in sq.limit(20).all():
            sev = "critical" if float(seed.quantity_on_hand) <= 0 else "warning"
            if NotificationService._insert_if_new(
                user.id,
                pref,
                dedup_key=f"seed-low-{seed.id}-{seed.stock_status}",
                category="inventory",
                severity=sev,
                title=f"Low Seed Stock: {seed.crop_name} ({seed.variety_name})",
                message=f"Remaining {float(seed.quantity_on_hand):.1f} {seed.unit} (reorder at {float(seed.reorder_level):.1f}).",
                action_url="/inventory",
                source_entity_type="SeedInventoryItem",
                source_entity_id=seed.id,
                farm_id=seed.farm_id,
            ):
                created_by_source["inventory"] += 1

        for fert in fq.limit(20).all():
            sev = "critical" if float(fert.quantity_on_hand) <= 0 else "warning"
            if NotificationService._insert_if_new(
                user.id,
                pref,
                dedup_key=f"fert-low-{fert.id}-{fert.stock_status}",
                category="inventory",
                severity=sev,
                title=f"Low Fertilizer Stock: {fert.product_name}",
                message=f"Remaining {float(fert.quantity_on_hand):.1f} {fert.unit} (reorder at {float(fert.reorder_level):.1f}).",
                action_url="/inventory",
                source_entity_type="FertilizerInventoryItem",
                source_entity_id=fert.id,
                farm_id=fert.farm_id,
            ):
                created_by_source["inventory"] += 1

        # 5. IoT Sensor Anomalies
        iq = IotSensorReading.query.filter(IotSensorReading.is_anomaly.is_(True))
        if accessible_farms is not None:
            iq = iq.filter(IotSensorReading.farm_id.in_(accessible_farms)) if accessible_farms else iq.filter(False)
        for reading in iq.order_by(IotSensorReading.id.desc()).limit(20).all():
            if NotificationService._insert_if_new(
                user.id,
                pref,
                dedup_key=f"iot-anomaly-{reading.id}",
                category="iot",
                severity="warning",
                title=f"IoT Telemetry Anomaly on Device #{reading.device_id}",
                message=reading.anomaly_reason or "Sensor threshold or spike anomaly detected.",
                action_url="/iot",
                source_entity_type="IotSensorReading",
                source_entity_id=reading.id,
                farm_id=reading.farm_id,
            ):
                created_by_source["iot"] += 1

        total_created = sum(created_by_source.values())
        AuditService.log(
            "notifications.synced",
            "notification",
            actor=user,
            details={"created_total": total_created, "by_source": created_by_source},
        )
        db.session.commit()
        return {
            "created_total": total_created,
            "created_by_source": created_by_source,
            "unread_summary": NotificationService.unread_summary(user),
        }

    @staticmethod
    def mark_read(user, notification_id: int) -> dict:
        note = Notification.query.filter_by(id=notification_id, user_id=user.id).first()
        if not note:
            raise ApiError("Notification not found.", status_code=404, code="NOT_FOUND")
        note.is_read = True
        note.read_at = note.read_at or utcnow()
        db.session.commit()
        return note.to_dict()

    @staticmethod
    def mark_all_read(user, category: str | None = None) -> dict:
        query = Notification.query.filter_by(user_id=user.id, is_archived=False, is_read=False)
        if category:
            query = query.filter(Notification.category == str(category).strip().lower())
        now = utcnow()
        updated = 0
        for note in query.all():
            note.is_read = True
            note.read_at = now
            updated += 1
        db.session.commit()
        return {"marked_read_count": updated, "unread_summary": NotificationService.unread_summary(user)}

    @staticmethod
    def archive_notification(user, notification_id: int) -> dict:
        note = Notification.query.filter_by(id=notification_id, user_id=user.id).first()
        if not note:
            raise ApiError("Notification not found.", status_code=404, code="NOT_FOUND")
        note.is_archived = True
        db.session.commit()
        return {"archived_id": notification_id}

    @staticmethod
    def get_digest(user) -> dict:
        pref = NotificationService._ensure_preference(user.id)
        db.session.commit()
        unread = Notification.query.filter_by(user_id=user.id, is_archived=False, is_read=False).all()
        unread.sort(key=lambda r: (-SEVERITY_RANK.get(r.severity, 1), -(r.id or 0)))
        deferred = [r.to_dict() for r in unread if r.channel == "digest"]
        return {
            "digest_frequency": pref.digest_frequency,
            "currently_in_quiet_hours": NotificationService._is_in_quiet_hours(pref),
            "unread_total": len(unread),
            "priority_items": [r.to_dict() for r in unread[:10]],
            "deferred_quiet_hours_count": len(deferred),
            "deferred_items": deferred[:10],
        }
