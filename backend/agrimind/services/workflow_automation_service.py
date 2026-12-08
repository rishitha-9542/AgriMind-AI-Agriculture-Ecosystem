"""Cross-Domain Workflow Automation Rules Engine & Dispatcher."""

from datetime import timedelta
import uuid

from agrimind.common.constants import AUTOMATION_ACTIONS, AUTOMATION_TRIGGERS, NOTIFICATION_SEVERITIES
from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.disease_intelligence import DiseaseOutbreakAlert
from agrimind.models.farm import Farm, FarmPlot
from agrimind.models.field_scouting import ScoutingMission
from agrimind.models.finance_credit import FarmLoan
from agrimind.models.inventory import FertilizerInventoryItem, SeedInventoryItem
from agrimind.models.irrigation import IrrigationSchedule
from agrimind.models.logistics_alerts import ColdChainAlert
from agrimind.models.notifications import Notification
from agrimind.models.weather import WeatherAdvisory
from agrimind.models.workflow_automation import AutomationExecutionLog, AutomationRule
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService

SEVERITY_ORDER = {"info": 1, "warning": 2, "critical": 3}


class WorkflowAutomationService:
    """Evaluates cross-domain condition rules and dispatches autonomous farm actions."""

    @staticmethod
    def _scope_farm_ids(user, rule_farm_id: int | None) -> list[int] | None:
        accessible = IotService._accessible_farm_ids(user)
        if rule_farm_id is not None:
            if accessible is not None and rule_farm_id not in accessible:
                return []
            return [rule_farm_id]
        return accessible

    @staticmethod
    def list_rules(user) -> list[dict]:
        rows = (
            AutomationRule.query.filter_by(user_id=user.id)
            .order_by(AutomationRule.is_active.desc(), AutomationRule.id.desc())
            .all()
        )
        return [r.to_dict() for r in rows]

    @staticmethod
    def create_rule(user, payload: dict) -> dict:
        name = str(payload.get("name") or "").strip()
        if not name:
            raise ApiError("Rule name is required.", status_code=400, code="VALIDATION_ERROR")

        trigger_type = str(payload.get("trigger_type") or "").strip().lower()
        if trigger_type not in AUTOMATION_TRIGGERS:
            raise ApiError(f"Unsupported trigger_type '{trigger_type}'.", status_code=400, code="VALIDATION_ERROR")

        action_type = str(payload.get("action_type") or "").strip().lower()
        if action_type not in AUTOMATION_ACTIONS:
            raise ApiError(f"Unsupported action_type '{action_type}'.", status_code=400, code="VALIDATION_ERROR")

        farm_id = payload.get("farm_id")
        if farm_id is not None and str(farm_id).strip() != "":
            farm = Farm.query.get(int(farm_id))
            if not farm:
                raise ApiError("Referenced farm not found.", status_code=404, code="NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            farm_id = farm.id
        else:
            farm_id = None

        cooldown = int(payload.get("cooldown_minutes", 60))
        if cooldown < 0 or cooldown > 10080:
            raise ApiError("cooldown_minutes must be between 0 and 10080.", status_code=400, code="VALIDATION_ERROR")

        rule = AutomationRule(
            user_id=user.id,
            farm_id=farm_id,
            name=name[:160],
            trigger_type=trigger_type,
            condition_json=dict(payload.get("condition") or {}),
            action_type=action_type,
            action_params_json=dict(payload.get("action_params") or {}),
            cooldown_minutes=cooldown,
            is_active=bool(payload.get("is_active", True)),
        )
        db.session.add(rule)
        db.session.flush()
        AuditService.log(
            "automation.rule_created",
            "automation_rule",
            entity_id=str(rule.id),
            actor=user,
            details={"trigger_type": trigger_type, "action_type": action_type},
        )
        db.session.commit()
        return rule.to_dict()

    @staticmethod
    def update_rule(user, rule_id: int, payload: dict) -> dict:
        rule = AutomationRule.query.filter_by(id=rule_id, user_id=user.id).first()
        if not rule:
            raise ApiError("Automation rule not found.", status_code=404, code="NOT_FOUND")

        if "name" in payload and str(payload["name"]).strip():
            rule.name = str(payload["name"]).strip()[:160]
        if "is_active" in payload:
            rule.is_active = bool(payload["is_active"])
        if "cooldown_minutes" in payload:
            cd = int(payload["cooldown_minutes"])
            if cd < 0 or cd > 10080:
                raise ApiError("cooldown_minutes out of range.", status_code=400, code="VALIDATION_ERROR")
            rule.cooldown_minutes = cd
        if "condition" in payload and isinstance(payload["condition"], dict):
            rule.condition_json = payload["condition"]
        if "action_params" in payload and isinstance(payload["action_params"], dict):
            rule.action_params_json = payload["action_params"]

        AuditService.log(
            "automation.rule_updated",
            "automation_rule",
            entity_id=str(rule.id),
            actor=user,
            details={"is_active": rule.is_active},
        )
        db.session.commit()
        return rule.to_dict()

    @staticmethod
    def delete_rule(user, rule_id: int) -> dict:
        rule = AutomationRule.query.filter_by(id=rule_id, user_id=user.id).first()
        if not rule:
            raise ApiError("Automation rule not found.", status_code=404, code="NOT_FOUND")
        db.session.delete(rule)
        AuditService.log("automation.rule_deleted", "automation_rule", entity_id=str(rule_id), actor=user)
        db.session.commit()
        return {"deleted_id": rule_id}

    @staticmethod
    def _match_weather(farm_ids: list[int] | None, cond: dict) -> list[dict]:
        q = WeatherAdvisory.query.filter_by(status="active")
        if farm_ids is not None:
            q = q.filter(WeatherAdvisory.farm_id.in_(farm_ids)) if farm_ids else q.filter(False)
        if cond.get("advisory_type"):
            q = q.filter(WeatherAdvisory.advisory_type == str(cond["advisory_type"]).strip())
        min_rank = SEVERITY_ORDER.get(str(cond.get("min_severity", "info")).lower(), 1)
        return [
            {"id": row.id, "farm_id": row.farm_id, "label": row.headline, "severity": row.severity}
            for row in q.all()
            if SEVERITY_ORDER.get(row.severity, 1) >= min_rank
        ]

    @staticmethod
    def _match_disease(farm_ids: list[int] | None, cond: dict) -> list[dict]:
        q = DiseaseOutbreakAlert.query.filter_by(status="active")
        if farm_ids is not None:
            q = (
                q.filter((DiseaseOutbreakAlert.farm_id.in_(farm_ids)) | (DiseaseOutbreakAlert.farm_id.is_(None)))
                if farm_ids
                else q.filter(DiseaseOutbreakAlert.farm_id.is_(None))
            )
        if cond.get("crop_name"):
            q = q.filter(DiseaseOutbreakAlert.crop_name.ilike(f"%{cond['crop_name']}%"))
        min_risk = float(cond.get("min_risk_score", 0))
        return [
            {"id": row.id, "farm_id": row.farm_id, "label": f"{row.disease_name} ({row.crop_name})"}
            for row in q.all()
            if float(row.epidemic_risk_score) >= min_risk
        ]

    @staticmethod
    def _match_inventory(farm_ids: list[int] | None, cond: dict) -> list[dict]:
        sq = SeedInventoryItem.query.filter(SeedInventoryItem.quantity_on_hand <= SeedInventoryItem.reorder_level)
        fq = FertilizerInventoryItem.query.filter(
            FertilizerInventoryItem.quantity_on_hand <= FertilizerInventoryItem.reorder_level
        )
        if farm_ids is not None:
            sq = sq.filter(SeedInventoryItem.farm_id.in_(farm_ids)) if farm_ids else sq.filter(False)
            fq = (
                fq.filter(FertilizerInventoryItem.farm_id.in_(farm_ids))
                if farm_ids
                else fq.filter(False)
            )
        matches = [
            {"id": s.id, "farm_id": s.farm_id, "label": f"Seed: {s.crop_name} ({s.variety_name})"}
            for s in sq.all()
        ]
        if str(cond.get("item_kind", "")).lower() != "seed":
            matches.extend(
                {"id": f.id, "farm_id": f.farm_id, "label": f"Fertilizer: {f.product_name}"}
                for f in fq.all()
            )
        return matches

    @staticmethod
    def _match_loans(farm_ids: list[int] | None, cond: dict) -> list[dict]:
        horizon_days = int(cond.get("horizon_days", 30))
        cutoff = utcnow().date() + timedelta(days=horizon_days)
        q = FarmLoan.query.filter(
            FarmLoan.status == "active",
            FarmLoan.maturity_date.isnot(None),
            FarmLoan.maturity_date <= cutoff,
        )
        if farm_ids is not None:
            q = q.filter(FarmLoan.farm_id.in_(farm_ids)) if farm_ids else q.filter(False)
        return [
            {"id": row.id, "farm_id": row.farm_id, "label": f"Loan {row.loan_code} matures {row.maturity_date}"}
            for row in q.all()
        ]

    @staticmethod
    def _match_cold_chain(_farm_ids: list[int] | None, cond: dict) -> list[dict]:
        min_delta = float(cond.get("min_delta_c", 0))
        rows = ColdChainAlert.query.filter_by(status="open").all()
        return [
            {"id": r.id, "farm_id": None, "label": f"Shipment #{r.shipment_id} temp {float(r.recorded_temp_c):.1f}C"}
            for r in rows
            if (float(r.recorded_temp_c) - float(r.target_temp_c)) >= min_delta
        ]

    @staticmethod
    def _find_matches(user, rule: AutomationRule) -> list[dict]:
        farm_ids = WorkflowAutomationService._scope_farm_ids(user, rule.farm_id)
        cond = rule.condition_json or {}
        dispatch = {
            "weather_advisory": WorkflowAutomationService._match_weather,
            "disease_outbreak": WorkflowAutomationService._match_disease,
            "low_inventory": WorkflowAutomationService._match_inventory,
            "loan_maturing": WorkflowAutomationService._match_loans,
            "cold_chain_excursion": WorkflowAutomationService._match_cold_chain,
        }
        matcher = dispatch.get(rule.trigger_type)
        return matcher(farm_ids, cond) if matcher else []

    @staticmethod
    def _execute_action(user, rule: AutomationRule, matches: list[dict]) -> tuple[str, dict]:
        params = rule.action_params_json or {}
        target_farm_id = rule.farm_id or next((m["farm_id"] for m in matches if m.get("farm_id")), None)
        sample_labels = ", ".join(m["label"] for m in matches[:3])

        if rule.action_type == "create_notification":
            sev = str(params.get("severity") or "warning").lower()
            if sev not in NOTIFICATION_SEVERITIES:
                sev = "warning"
            note = Notification(
                user_id=user.id,
                farm_id=target_farm_id,
                category="automation",
                severity=sev,
                title=str(params.get("title") or f"Automation: {rule.name}")[:180],
                message=f"Rule '{rule.name}' matched {len(matches)} item(s): {sample_labels}.",
                action_url=str(params.get("action_url") or "/notifications")[:240],
                source_entity_type="AutomationRule",
                source_entity_id=rule.id,
                channel="in_app",
                metadata_json={"rule_id": rule.id, "matched_count": len(matches)},
            )
            db.session.add(note)
            db.session.flush()
            return (
                f"Dispatched notification #{note.id} for {len(matches)} matched signal(s).",
                {"notification_id": note.id},
            )

        if rule.action_type == "schedule_scouting_mission":
            plot_id = params.get("plot_id")
            plot = FarmPlot.query.get(int(plot_id)) if plot_id else None
            if not plot and target_farm_id:
                plot = FarmPlot.query.filter_by(farm_id=target_farm_id).order_by(FarmPlot.id.asc()).first()
            if not plot:
                accessible = IotService._accessible_farm_ids(user)
                pq = FarmPlot.query
                if accessible is not None:
                    pq = pq.filter(FarmPlot.farm_id.in_(accessible)) if accessible else pq.filter(False)
                plot = pq.order_by(FarmPlot.id.asc()).first()
            if not plot:
                raise ApiError(
                    "No accessible plot available for automated scouting mission.",
                    status_code=400,
                    code="MISSING_TARGET_PLOT",
                )
            mission = ScoutingMission(
                farm_id=plot.farm_id,
                plot_id=plot.id,
                assigned_scout_id=user.id,
                created_by_id=user.id,
                mission_code=f"AUTO-SCT-{uuid.uuid4().hex[:8].upper()}",
                title=str(params.get("title") or f"Auto-Scout: {rule.name}")[:160],
                target_focus=str(params.get("target_focus") or "pest_infestation")[:40],
                scheduled_date=utcnow().date(),
                priority=str(params.get("priority") or "urgent")[:20],
                status="planned",
                findings_summary=f"Auto-scheduled by rule '{rule.name}' ({sample_labels}).",
            )
            db.session.add(mission)
            db.session.flush()
            return (
                f"Scheduled scouting mission {mission.mission_code} on plot #{plot.id}.",
                {"scouting_mission_id": mission.id, "mission_code": mission.mission_code},
            )

        if rule.action_type == "pause_irrigation_schedule":
            sq = IrrigationSchedule.query.filter_by(status="active")
            if params.get("plot_id"):
                sq = sq.filter(IrrigationSchedule.plot_id == int(params["plot_id"]))
            elif target_farm_id:
                sq = sq.filter(IrrigationSchedule.farm_id == target_farm_id)
            else:
                accessible = IotService._accessible_farm_ids(user)
                if accessible is not None:
                    sq = sq.filter(IrrigationSchedule.farm_id.in_(accessible)) if accessible else sq.filter(False)
            paused_ids = []
            for sched in sq.all():
                sched.status = "paused"
                sched.notes = f"{sched.notes or ''} [Auto-paused by {rule.name}]".strip()
                paused_ids.append(sched.id)
            return (
                f"Paused {len(paused_ids)} active irrigation schedule(s).",
                {"paused_schedule_ids": paused_ids},
            )

        raise ApiError(f"Unsupported action_type '{rule.action_type}'.", status_code=400, code="VALIDATION_ERROR")

    @staticmethod
    def evaluate_rule(user, rule_id: int, dry_run: bool = False) -> dict:
        rule = AutomationRule.query.filter_by(id=rule_id, user_id=user.id).first()
        if not rule:
            raise ApiError("Automation rule not found.", status_code=404, code="NOT_FOUND")

        matches = WorkflowAutomationService._find_matches(user, rule)
        now = utcnow()
        if not matches:
            log = AutomationExecutionLog(
                rule_id=rule.id,
                farm_id=rule.farm_id,
                executed_by_id=user.id,
                trigger_type=rule.trigger_type,
                action_type=rule.action_type,
                dry_run=dry_run,
                status="no_match",
                matched_count=0,
                result_summary="No active domain conditions matched this rule.",
                action_artifact_json={},
                executed_at=now,
            )
            db.session.add(log)
            db.session.commit()
            return log.to_dict()

        if dry_run:
            log = AutomationExecutionLog(
                rule_id=rule.id,
                farm_id=rule.farm_id,
                executed_by_id=user.id,
                trigger_type=rule.trigger_type,
                action_type=rule.action_type,
                dry_run=True,
                status="dry_run",
                matched_count=len(matches),
                result_summary=f"Dry-run matched {len(matches)} item(s); would execute '{rule.action_type}'.",
                action_artifact_json={"sample_matches": matches[:5]},
                executed_at=now,
            )
            db.session.add(log)
            db.session.commit()
            return log.to_dict()

        if rule.last_triggered_at and rule.cooldown_minutes > 0:
            elapsed = (now - rule.last_triggered_at).total_seconds()
            if elapsed < rule.cooldown_minutes * 60:
                log = AutomationExecutionLog(
                    rule_id=rule.id,
                    farm_id=rule.farm_id,
                    executed_by_id=user.id,
                    trigger_type=rule.trigger_type,
                    action_type=rule.action_type,
                    dry_run=False,
                    status="skipped_cooldown",
                    matched_count=len(matches),
                    result_summary=f"Matched {len(matches)} item(s) but deferred by {rule.cooldown_minutes}m cooldown.",
                    action_artifact_json={"sample_matches": matches[:5]},
                    executed_at=now,
                )
                db.session.add(log)
                db.session.commit()
                return log.to_dict()

        summary, artifact = WorkflowAutomationService._execute_action(user, rule, matches)
        rule.last_triggered_at = now
        rule.trigger_count += 1
        log = AutomationExecutionLog(
            rule_id=rule.id,
            farm_id=rule.farm_id,
            executed_by_id=user.id,
            trigger_type=rule.trigger_type,
            action_type=rule.action_type,
            dry_run=False,
            status="executed",
            matched_count=len(matches),
            result_summary=summary[:400],
            action_artifact_json=artifact,
            executed_at=now,
        )
        db.session.add(log)
        AuditService.log(
            "automation.rule_executed",
            "automation_rule",
            entity_id=str(rule.id),
            actor=user,
            details={"matched_count": len(matches), "action_type": rule.action_type, "artifact": artifact},
        )
        db.session.commit()
        return log.to_dict()

    @staticmethod
    def evaluate_all_active(user, dry_run: bool = False) -> dict:
        rules = AutomationRule.query.filter_by(user_id=user.id, is_active=True).order_by(AutomationRule.id.asc()).all()
        results = [WorkflowAutomationService.evaluate_rule(user, r.id, dry_run=dry_run) for r in rules]
        return {
            "evaluated_rules": len(results),
            "executed_count": sum(1 for r in results if r["status"] == "executed"),
            "results": results,
        }

    @staticmethod
    def list_executions(user, page: int, per_page: int) -> dict:
        query = (
            AutomationExecutionLog.query.join(AutomationRule)
            .filter(AutomationRule.user_id == user.id)
            .order_by(AutomationExecutionLog.executed_at.desc(), AutomationExecutionLog.id.desc())
        )
        return paginate_query(query, lambda row: row.to_dict(), page, per_page)

    @staticmethod
    def sign_webhook_payload(secret: str, canonical_payload: str, timestamp: int | None = None) -> tuple[str, str, int]:
        import hashlib
        import hmac
        import time

        ts = int(timestamp if timestamp is not None else time.time())
        body_bytes = canonical_payload.encode("utf-8")
        signed_msg = f"{ts}.{canonical_payload}".encode("utf-8")
        sig = hmac.new(secret.encode("utf-8"), signed_msg, hashlib.sha256).hexdigest()
        payload_sha = hashlib.sha256(body_bytes).hexdigest()
        return f"t={ts},v1={sig}", payload_sha, ts

    @staticmethod
    def verify_webhook_signature(
        secret: str,
        canonical_payload: str,
        signature_header: str,
        *,
        tolerance_seconds: int = 300,
        now_ts: int | None = None,
    ) -> dict:
        import hmac
        import time

        parts = {}
        for chunk in str(signature_header or "").split(","):
            if "=" in chunk:
                k, v = chunk.split("=", 1)
                parts[k.strip()] = v.strip()

        if "t" not in parts or "v1" not in parts or not parts["t"].isdigit():
            raise ApiError("Malformed webhook signature header.", status_code=400, code="MALFORMED_SIGNATURE")

        ts = int(parts["t"])
        current_ts = int(now_ts if now_ts is not None else time.time())
        if abs(current_ts - ts) > int(tolerance_seconds):
            raise ApiError("Webhook signature timestamp expired (replay window exceeded).", status_code=401, code="WEBHOOK_REPLAY_EXPIRED")

        expected_sig = WorkflowAutomationService.sign_webhook_payload(secret, canonical_payload, timestamp=ts)[0].split("v1=")[1]
        if not hmac.compare_digest(parts["v1"], expected_sig):
            raise ApiError("Invalid webhook HMAC-SHA256 signature.", status_code=401, code="INVALID_WEBHOOK_SIGNATURE")

        return {"valid": True, "timestamp": ts}

    @staticmethod
    def _validate_webhook_target_url(target_url: str) -> str:
        from urllib.parse import urlparse

        url = str(target_url or "").strip()
        parsed = urlparse(url)
        if parsed.scheme not in {"https", "http"} or not parsed.netloc:
            raise ApiError("Webhook target_url must be a valid HTTP(S) URL.", status_code=400, code="INVALID_WEBHOOK_URL")
        host = (parsed.hostname or "").lower()
        blocked_hosts = {"169.254.169.254", "metadata.google.internal", "127.0.0.1", "localhost", "::1"}
        if host in blocked_hosts:
            raise ApiError("Webhook target_url cannot point to loopback or cloud metadata endpoints.", status_code=400, code="SSRF_BLOCKED")
        return url[:300]

    @staticmethod
    def list_webhook_deliveries(user, rule_id: int | None = None) -> list[dict]:
        from agrimind.models.workflow_webhook import AutomationWebhookDelivery

        q = AutomationWebhookDelivery.query.join(AutomationRule).filter(AutomationRule.user_id == user.id)
        if rule_id is not None:
            q = q.filter(AutomationWebhookDelivery.rule_id == int(rule_id))
        return [d.to_dict() for d in q.order_by(AutomationWebhookDelivery.dispatched_at.desc()).limit(50).all()]

    @staticmethod
    def dispatch_signed_webhook(user, rule_id: int, target_url: str, event_context: dict | None = None) -> dict:
        import json
        from flask import current_app
        from agrimind.models.workflow_webhook import AutomationWebhookDelivery

        rule = db.session.get(AutomationRule, rule_id)
        if not rule:
            raise ApiError("Automation rule not found.", status_code=404, code="NOT_FOUND")
        role_name = str(getattr(user.role, "name", user.role) or "")
        if rule.user_id != user.id and role_name not in {"admin", "super_admin"}:
            raise ApiError("You do not have permission to dispatch webhooks for this rule.", status_code=403, code="FORBIDDEN")

        clean_url = WorkflowAutomationService._validate_webhook_target_url(target_url)
        delivery_uid = f"WHK-{uuid.uuid4().hex[:8].upper()}"
        now = utcnow()
        body = {
            "delivery_uid": delivery_uid,
            "rule_id": rule.id,
            "rule_name": rule.name,
            "trigger_type": rule.trigger_type,
            "action_type": rule.action_type,
            "farm_id": rule.farm_id,
            "dispatched_at": now.isoformat(),
            "context": dict(event_context or {}),
        }
        canonical = json.dumps(body, sort_keys=True, separators=(",", ":"))
        secret = str(current_app.config.get("WEBHOOK_SIGNING_SECRET") or current_app.config["SECRET_KEY"])
        sig_header, payload_sha, _ = WorkflowAutomationService.sign_webhook_payload(secret, canonical)

        rec = AutomationWebhookDelivery(
            rule_id=rule.id,
            dispatched_by_id=user.id,
            delivery_uid=delivery_uid,
            target_url=clean_url,
            signature_header=sig_header,
            payload_sha256=payload_sha,
            payload_json=body,
            status="signed_queued",
            dispatched_at=now,
        )
        db.session.add(rec)
        db.session.flush()
        AuditService.log(
            "automation.webhook_signed_dispatched",
            "automation_webhook_delivery",
            entity_id=str(rec.id),
            actor=user,
            details={"delivery_uid": delivery_uid, "rule_id": rule.id, "payload_sha256": payload_sha},
        )
        db.session.commit()
        return rec.to_dict()
