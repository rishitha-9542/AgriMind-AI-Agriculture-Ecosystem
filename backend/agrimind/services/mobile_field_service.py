"""Phase 6 Mobile Field Hub & Offline-First Synchronization Service."""

from datetime import datetime
import uuid

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.farm import Farm, FarmPlot, PlotHistory
from agrimind.models.field_scouting import ScoutingMission
from agrimind.models.irrigation import IrrigationSchedule, WaterConsumptionLog
from agrimind.models.mobile_field import FieldQuickCapture, MobileFieldSyncBatch
from agrimind.models.notifications import Notification
from agrimind.models.weather import WeatherAdvisory
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService

CAPTURE_TYPES = ("irrigation_log", "crop_health_note", "scouting_note")


class MobileFieldService:
    """Provides low-bandwidth mobile packets and idempotent offline batch synchronization."""

    @staticmethod
    def get_mobile_summary(user) -> dict:
        accessible_farms = IotService._accessible_farm_ids(user)
        fq = Farm.query
        pq = FarmPlot.query
        sq = IrrigationSchedule.query.filter_by(status="active")
        wq = WeatherAdvisory.query.filter_by(status="active")
        if accessible_farms is not None:
            if accessible_farms:
                fq = fq.filter(Farm.id.in_(accessible_farms))
                pq = pq.filter(FarmPlot.farm_id.in_(accessible_farms))
                sq = sq.filter(IrrigationSchedule.farm_id.in_(accessible_farms))
                wq = wq.filter(WeatherAdvisory.farm_id.in_(accessible_farms))
            else:
                fq = fq.filter(False)
                pq = pq.filter(False)
                sq = sq.filter(False)
                wq = wq.filter(False)

        farms = fq.order_by(Farm.id.asc()).limit(25).all()
        plots = pq.order_by(FarmPlot.id.asc()).limit(60).all()
        unread_alerts = Notification.query.filter_by(user_id=user.id, is_archived=False, is_read=False).count()
        recent_captures = (
            FieldQuickCapture.query.filter_by(user_id=user.id)
            .order_by(FieldQuickCapture.id.desc())
            .limit(10)
            .all()
        )
        return {
            "generated_at": utcnow().isoformat(),
            "farms": [{"id": f.id, "name": f.name, "district": f.district} for f in farms],
            "plots": [{"id": p.id, "farm_id": p.farm_id, "name": p.name, "current_crop": p.current_crop} for p in plots],
            "active_schedules_count": sq.count(),
            "active_weather_advisories_count": wq.count(),
            "unread_notifications_count": unread_alerts,
            "recent_captures": [c.to_dict() for c in recent_captures],
        }

    @staticmethod
    def _apply_capture(user, farm: Farm, plot: FarmPlot | None, capture_type: str, item_payload: dict) -> tuple[str, int, str]:
        if capture_type == "irrigation_log":
            if not plot:
                raise ApiError("plot_id is required for irrigation_log captures.", status_code=400, code="VALIDATION_ERROR")
            volume = float(item_payload.get("volume_liters") or 0)
            if volume <= 0:
                raise ApiError("volume_liters must be positive.", status_code=400, code="VALIDATION_ERROR")
            log = WaterConsumptionLog(
                farm_id=farm.id,
                plot_id=plot.id,
                logged_by_id=user.id,
                log_code=f"MOB-WTR-{uuid.uuid4().hex[:8].upper()}",
                irrigated_date=utcnow().date(),
                water_source=str(item_payload.get("water_source") or "borewell")[:40],
                irrigation_method=str(item_payload.get("irrigation_method") or plot.irrigation_type or "Drip")[:40],
                volume_liters=volume,
                duration_minutes=int(item_payload.get("duration_minutes") or 30),
                notes=str(item_payload.get("notes") or "Synced via offline mobile hub"),
            )
            db.session.add(log)
            db.session.flush()
            return "WaterConsumptionLog", log.id, f"Logged {volume:.0f}L irrigation on {plot.name}."

        if capture_type == "crop_health_note":
            if not plot:
                raise ApiError("plot_id is required for crop_health_note captures.", status_code=400, code="VALIDATION_ERROR")
            note_text = str(item_payload.get("notes") or item_payload.get("observation") or "Mobile crop inspection recorded.").strip()
            hist = PlotHistory(
                plot_id=plot.id,
                changed_by_id=user.id,
                event_type="mobile_field_observation",
                new_status=plot.status,
                notes=note_text[:500],
            )
            db.session.add(hist)
            db.session.flush()
            return "PlotHistory", hist.id, f"Recorded crop note on {plot.name}."

        if capture_type == "scouting_note":
            if not plot:
                raise ApiError("plot_id is required for scouting_note captures.", status_code=400, code="VALIDATION_ERROR")
            summary = str(item_payload.get("notes") or item_payload.get("finding") or "Field scouting observation").strip()
            mission = ScoutingMission(
                farm_id=farm.id,
                plot_id=plot.id,
                assigned_scout_id=user.id,
                created_by_id=user.id,
                mission_code=f"MOB-SCT-{uuid.uuid4().hex[:8].upper()}",
                title=str(item_payload.get("title") or f"Mobile Field Check ({plot.name})")[:160],
                target_focus=str(item_payload.get("target_focus") or "crop_vigor")[:40],
                scheduled_date=utcnow().date(),
                priority=str(item_payload.get("priority") or "normal")[:20],
                status="completed",
                findings_summary=summary,
            )
            db.session.add(mission)
            db.session.flush()
            return "ScoutingMission", mission.id, f"Logged mobile scouting mission {mission.mission_code}."

        raise ApiError(f"Unsupported capture_type '{capture_type}'.", status_code=400, code="VALIDATION_ERROR")

    @staticmethod
    def sync_offline_batch(user, payload: dict) -> dict:
        items = payload.get("items")
        if not isinstance(items, list) or len(items) == 0:
            raise ApiError("items must be a non-empty list of offline captures.", status_code=400, code="VALIDATION_ERROR")
        if len(items) > 100:
            raise ApiError("Maximum 100 offline captures per sync batch.", status_code=400, code="VALIDATION_ERROR")

        batch_uuid = str(payload.get("batch_uuid") or f"BATCH-{uuid.uuid4().hex[:12]}").strip()[:64]
        existing_batch = MobileFieldSyncBatch.query.filter_by(batch_uuid=batch_uuid).first()
        if existing_batch:
            return {
                "batch": existing_batch.to_dict(),
                "results": [c.to_dict() for c in existing_batch.captures.order_by(FieldQuickCapture.id.asc()).all()],
            }

        batch = MobileFieldSyncBatch(
            user_id=user.id,
            device_label=str(payload.get("device_label") or "Mobile Field Client")[:100],
            batch_uuid=batch_uuid,
            received_items_count=len(items),
            applied_items_count=0,
            duplicate_skipped_count=0,
            failed_items_count=0,
            synced_at=utcnow(),
        )
        db.session.add(batch)
        db.session.flush()

        results = []
        for idx, raw in enumerate(items):
            if not isinstance(raw, dict):
                batch.failed_items_count += 1
                results.append({"index": idx, "sync_status": "rejected", "error": "Invalid capture object."})
                continue

            client_id = str(raw.get("offline_client_id") or "").strip()[:80]
            if not client_id:
                batch.failed_items_count += 1
                results.append({"index": idx, "sync_status": "rejected", "error": "offline_client_id is required."})
                continue

            prior = FieldQuickCapture.query.filter_by(user_id=user.id, offline_client_id=client_id).first()
            if prior:
                batch.duplicate_skipped_count += 1
                dup_dict = prior.to_dict()
                dup_dict["sync_status"] = "duplicate"
                results.append(dup_dict)
                continue

            capture_type = str(raw.get("capture_type") or "").strip().lower()
            if capture_type not in CAPTURE_TYPES:
                batch.failed_items_count += 1
                results.append({"index": idx, "offline_client_id": client_id, "sync_status": "rejected", "error": f"Unknown capture_type '{capture_type}'."})
                continue

            farm_id = raw.get("farm_id")
            plot_id = raw.get("plot_id")
            plot = db.session.get(FarmPlot, int(plot_id)) if plot_id else None
            farm = db.session.get(Farm, int(farm_id)) if farm_id else (plot.farm if plot else None)
            if not farm:
                batch.failed_items_count += 1
                results.append({"index": idx, "offline_client_id": client_id, "sync_status": "rejected", "error": "Valid farm_id is required."})
                continue
            try:
                FarmService._ensure_farm_write_access(user, farm)
            except ApiError as exc:
                batch.failed_items_count += 1
                results.append({"index": idx, "offline_client_id": client_id, "sync_status": "rejected", "error": exc.message})
                continue

            captured_at = utcnow()
            if raw.get("captured_at"):
                try:
                    captured_at = datetime.fromisoformat(str(raw["captured_at"]).replace("Z", "+00:00")).replace(tzinfo=None)
                except ValueError:
                    pass

            item_payload = dict(raw.get("payload") or {})
            expected_plot_ts = raw.get("expected_plot_updated_at")
            has_conflict = False
            if plot and expected_plot_ts and plot.updated_at:
                try:
                    expected_dt = datetime.fromisoformat(str(expected_plot_ts).replace("Z", "+00:00")).replace(tzinfo=None)
                    if plot.updated_at.replace(tzinfo=None) > expected_dt:
                        has_conflict = True
                except ValueError:
                    pass

            if has_conflict:
                cap = FieldQuickCapture(
                    batch_id=batch.id,
                    user_id=user.id,
                    farm_id=farm.id,
                    plot_id=plot.id,
                    offline_client_id=client_id,
                    capture_type=capture_type,
                    captured_at=captured_at,
                    latitude=raw.get("latitude"),
                    longitude=raw.get("longitude"),
                    payload_json=item_payload,
                    sync_status="conflict_pending",
                    notes=f"Stale plot snapshot: server updated at {plot.updated_at.isoformat()} after offline capture.",
                )
                db.session.add(cap)
                db.session.flush()
                batch.failed_items_count += 1
                results.append(cap.to_dict())
                continue

            try:
                target_type, target_id, note = MobileFieldService._apply_capture(user, farm, plot, capture_type, item_payload)
                cap = FieldQuickCapture(
                    batch_id=batch.id,
                    user_id=user.id,
                    farm_id=farm.id,
                    plot_id=plot.id if plot else None,
                    offline_client_id=client_id,
                    capture_type=capture_type,
                    captured_at=captured_at,
                    latitude=raw.get("latitude"),
                    longitude=raw.get("longitude"),
                    payload_json=item_payload,
                    sync_status="applied",
                    target_entity_type=target_type,
                    target_entity_id=target_id,
                    notes=note[:300],
                )
                db.session.add(cap)
                db.session.flush()
                batch.applied_items_count += 1
                results.append(cap.to_dict())
            except ApiError as exc:
                batch.failed_items_count += 1
                results.append({"index": idx, "offline_client_id": client_id, "sync_status": "rejected", "error": exc.message})

        AuditService.log(
            "mobile.offline_batch_synced",
            "mobile_field_sync_batch",
            entity_id=str(batch.id),
            actor=user,
            details={
                "received": batch.received_items_count,
                "applied": batch.applied_items_count,
                "duplicates": batch.duplicate_skipped_count,
                "failed": batch.failed_items_count,
            },
        )
        db.session.commit()
        return {"batch": batch.to_dict(), "results": results}

    @staticmethod
    def list_captures(user, page: int, per_page: int) -> dict:
        q = FieldQuickCapture.query.filter_by(user_id=user.id).order_by(FieldQuickCapture.id.desc())
        return paginate_query(q, lambda c: c.to_dict(), page, per_page)

    @staticmethod
    def list_batches(user) -> list[dict]:
        rows = MobileFieldSyncBatch.query.filter_by(user_id=user.id).order_by(MobileFieldSyncBatch.id.desc()).limit(25).all()
        return [b.to_dict() for b in rows]

    @staticmethod
    def resolve_capture_conflict(user, capture_id: int, resolution: str) -> dict:
        cap = db.session.get(FieldQuickCapture, capture_id)
        if not cap:
            raise ApiError("Offline capture not found.", status_code=404, code="NOT_FOUND")
        role_name = str(getattr(user.role, "name", user.role) or "")
        if cap.user_id != user.id and role_name not in {"admin", "super_admin"}:
            raise ApiError("You do not have permission to resolve this capture conflict.", status_code=403, code="FORBIDDEN")
        if cap.sync_status != "conflict_pending":
            raise ApiError("Only pending offline conflicts can be resolved.", status_code=400, code="NO_PENDING_CONFLICT")

        choice = str(resolution or "").strip().lower()
        if choice not in {"accept_client", "keep_server"}:
            raise ApiError("resolution must be 'accept_client' or 'keep_server'.", status_code=400, code="VALIDATION_ERROR")

        if choice == "accept_client":
            farm = db.session.get(Farm, cap.farm_id)
            plot = db.session.get(FarmPlot, cap.plot_id) if cap.plot_id else None
            target_type, target_id, note = MobileFieldService._apply_capture(
                user, farm, plot, cap.capture_type, dict(cap.payload_json or {})
            )
            cap.target_entity_type = target_type
            cap.target_entity_id = target_id
            cap.sync_status = "conflict_resolved_client"
            cap.notes = f"Resolved (client override): {note}"[:300]
        else:
            cap.sync_status = "conflict_kept_server"
            cap.notes = "Resolved conflict by keeping newer server record."

        AuditService.log(
            "mobile.offline_conflict_resolved",
            "field_quick_capture",
            entity_id=str(cap.id),
            actor=user,
            details={"resolution": choice, "sync_status": cap.sync_status},
        )
        db.session.commit()
        return cap.to_dict()
