"""Phase 6 IoT Device Registry, Telemetry Ingestion, Anomaly Detection & Rule Evaluation Service."""

import csv
from datetime import timedelta
import hashlib
import io
import secrets

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.farm import Farm, FarmPlot
from agrimind.models.iot import (
    IotAlertRule,
    IotDevice,
    IotDeviceCalibrationLog,
    IotEdgeGatewaySync,
    IotRuleAlertEvent,
    IotSensorReading,
)
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService

PHYSICAL_LIMITS = {
    "soil_moisture_pct": (0.0, 100.0),
    "soil_temp_c": (-10.0, 65.0),
    "soil_ec_ds_m": (0.0, 20.0),
    "soil_ph": (2.5, 11.5),
    "air_temp_c": (-25.0, 60.0),
    "humidity_pct": (0.0, 100.0),
    "rainfall_mm": (0.0, 500.0),
    "water_flow_lpm": (0.0, 25000.0),
}

SPIKE_LIMITS = {
    "soil_moisture_pct": 25.0,
    "soil_temp_c": 12.0,
    "soil_ec_ds_m": 3.5,
    "soil_ph": 1.8,
    "air_temp_c": 14.0,
}


def _hash_device_key(raw_key: str) -> str:
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()


def _generate_device_key() -> tuple[str, str, str]:
    raw_key = f"agm_dev_{secrets.token_urlsafe(24)}"
    return raw_key, raw_key[:12], _hash_device_key(raw_key)


class IotService:
    @staticmethod
    def _accessible_farm_ids(user: User) -> list[int] | None:
        perms = set(user.permissions)
        if "farms:read_all" in perms:
            return None
        query = Farm.query
        conditions = []
        if "farms:read_own" in perms:
            conditions.append(Farm.owner_id == user.id)
        if "farms:read_assigned" in perms:
            conditions.append(Farm.assigned_officer_id == user.id)
        if not conditions:
            return []
        from sqlalchemy import or_

        return [f.id for f in query.filter(or_(*conditions)).all()]

    @staticmethod
    def _validate_farm_and_plot(user: User, farm_id: int, plot_id: int | None, write: bool = False) -> tuple[Farm, FarmPlot | None]:
        farm = FarmRepository.get_by_id(farm_id)
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        if write:
            FarmService._ensure_farm_write_access(user, farm)
        else:
            FarmService._ensure_farm_read_access(user, farm)
        plot = None
        if plot_id is not None:
            plot = PlotRepository.get_by_id(plot_id)
            if not plot or plot.farm_id != farm.id:
                raise ApiError("Plot does not belong to the selected farm.", status_code=400, code="INVALID_PLOT")
        return farm, plot

    @staticmethod
    def list_devices(
        user: User,
        page: int,
        per_page: int,
        farm_id: int | None = None,
        device_type: str | None = None,
        status: str | None = None,
    ) -> dict:
        query = IotDevice.query.order_by(IotDevice.created_at.desc(), IotDevice.id.desc())
        if farm_id is not None:
            FarmService._ensure_farm_read_access(
                user, FarmRepository.get_by_id(farm_id) or _raise_farm_missing()
            )
            query = query.filter(IotDevice.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return {
                        "items": [],
                        "pagination": {"page": page, "per_page": per_page, "total": 0, "pages": 0},
                    }
                query = query.filter(IotDevice.farm_id.in_(farm_ids))
        if device_type:
            query = query.filter(IotDevice.device_type == device_type)
        if status:
            query = query.filter(IotDevice.status == status)
        return paginate_query(query, lambda d: d.to_dict(), page, per_page)

    @staticmethod
    def register_device(user: User, payload: dict) -> dict:
        farm, plot = IotService._validate_farm_and_plot(
            user, payload["farm_id"], payload.get("plot_id"), write=True
        )
        uid = payload["device_uid"].strip()
        if IotDevice.query.filter_by(device_uid=uid).first():
            raise ApiError(
                f"IoT device UID '{uid}' is already registered.",
                status_code=409,
                code="DUPLICATE_DEVICE_UID",
            )
        raw_key, key_prefix, key_hash = _generate_device_key()
        device = IotDevice(
            farm_id=farm.id,
            plot_id=plot.id if plot else None,
            registered_by_id=user.id,
            device_uid=uid,
            name=payload["name"].strip(),
            device_type=payload["device_type"],
            manufacturer=payload.get("manufacturer"),
            firmware_version=payload.get("firmware_version", "1.0.0"),
            api_key_hash=key_hash,
            api_key_prefix=key_prefix,
            sampling_interval_sec=payload.get("sampling_interval_sec", 900),
            calibration_offset=payload.get("calibration_offset", 0.0),
            notes=payload.get("notes"),
            status="online",
        )
        db.session.add(device)
        db.session.flush()
        AuditService.log(
            action="iot.device_registered",
            entity_type="iot_device",
            entity_id=device.id,
            actor=user,
            details={"device_uid": uid, "farm_id": farm.id, "device_type": device.device_type},
        )
        db.session.commit()
        result = device.to_dict()
        result["api_key"] = raw_key
        return result

    @staticmethod
    def get_device(user: User, device_id: int) -> dict:
        device = db.session.get(IotDevice, device_id)
        if not device:
            raise ApiError("IoT device not found.", status_code=404, code="DEVICE_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, device.farm)
        return device.to_dict()

    @staticmethod
    def update_device(user: User, device_id: int, payload: dict) -> dict:
        device = db.session.get(IotDevice, device_id)
        if not device:
            raise ApiError("IoT device not found.", status_code=404, code="DEVICE_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, device.farm)

        if "plot_id" in payload:
            _, plot = IotService._validate_farm_and_plot(user, device.farm_id, payload.get("plot_id"), write=True)
            device.plot_id = plot.id if plot else None

        for field in ("name", "firmware_version", "sampling_interval_sec", "calibration_offset", "status", "notes"):
            if field in payload:
                setattr(device, field, payload[field])

        AuditService.log(
            action="iot.device_updated",
            entity_type="iot_device",
            entity_id=device.id,
            actor=user,
            details={"fields": sorted(payload.keys())},
        )
        db.session.commit()
        return device.to_dict()

    @staticmethod
    def rotate_device_key(user: User, device_id: int) -> dict:
        device = db.session.get(IotDevice, device_id)
        if not device:
            raise ApiError("IoT device not found.", status_code=404, code="DEVICE_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, device.farm)
        raw_key, key_prefix, key_hash = _generate_device_key()
        device.api_key_hash = key_hash
        device.api_key_prefix = key_prefix
        AuditService.log(
            action="iot.device_key_rotated",
            entity_type="iot_device",
            entity_id=device.id,
            actor=user,
            details={"device_uid": device.device_uid, "new_prefix": key_prefix},
        )
        db.session.commit()
        data = device.to_dict()
        data["api_key"] = raw_key
        return data

    @staticmethod
    def _evaluate_anomalies_and_rules(device: IotDevice, metrics: dict, recorded_at) -> tuple[bool, list[str], list[dict]]:
        reasons: list[str] = []
        triggered_rules: list[dict] = []

        # 1. Physical bounds check
        for key, (low, high) in PHYSICAL_LIMITS.items():
            val = metrics.get(key)
            if val is not None and (val < low or val > high):
                reasons.append(f"{key}={val} outside physical bounds [{low}, {high}]")

        # 2. Sudden spike check against rolling mean of up to last 5 clean readings
        recent = (
            IotSensorReading.query.filter_by(device_id=device.id, is_anomaly=False)
            .order_by(IotSensorReading.recorded_at.desc())
            .limit(5)
            .all()
        )
        if recent:
            for key, max_delta in SPIKE_LIMITS.items():
                val = metrics.get(key)
                hist_vals = [float(getattr(r, key)) for r in recent if getattr(r, key) is not None]
                if val is not None and hist_vals:
                    baseline = sum(hist_vals) / len(hist_vals)
                    if abs(val - baseline) > max_delta:
                        reasons.append(f"{key} sudden shift {val} vs rolling avg {baseline:.2f}")

        # 3. Low battery health flag
        batt = metrics.get("battery_pct")
        if batt is not None and batt < 18.0:
            reasons.append(f"Low device battery ({batt:.1f}%)")

        # 4. Configured threshold rules
        active_rules = IotAlertRule.query.filter(
            IotAlertRule.farm_id == device.farm_id,
            IotAlertRule.is_active.is_(True),
            db.or_(IotAlertRule.device_id == device.id, IotAlertRule.device_id.is_(None)),
        ).all()

        for rule in active_rules:
            if rule.plot_id is not None and rule.plot_id != device.plot_id:
                continue
            metric_val = metrics.get(rule.metric_key)
            if metric_val is None:
                continue
            tmin = float(rule.threshold_min) if rule.threshold_min is not None else None
            tmax = float(rule.threshold_max) if rule.threshold_max is not None else None
            matched = False
            if rule.operator == "gt" and tmax is not None:
                matched = metric_val > tmax
            elif rule.operator == "gte" and tmax is not None:
                matched = metric_val >= tmax
            elif rule.operator == "lt" and tmin is not None:
                matched = metric_val < tmin
            elif rule.operator == "lte" and tmin is not None:
                matched = metric_val <= tmin
            elif rule.operator == "outside_range" and tmin is not None and tmax is not None:
                matched = metric_val < tmin or metric_val > tmax

            if matched:
                in_cooldown = (
                    rule.last_triggered_at is not None
                    and (recorded_at - rule.last_triggered_at) < timedelta(minutes=rule.cooldown_minutes)
                )
                reasons.append(f"Rule '{rule.name}' [{rule.severity}]: {rule.metric_key}={metric_val}")
                if not in_cooldown:
                    rule.last_triggered_at = recorded_at
                triggered_rules.append(
                    {
                        "rule_id": rule.id,
                        "name": rule.name,
                        "severity": rule.severity,
                        "metric_key": rule.metric_key,
                        "value": metric_val,
                        "in_cooldown": in_cooldown,
                    }
                )

        return bool(reasons), reasons, triggered_rules

    @staticmethod
    def _persist_reading(device: IotDevice, payload: dict) -> dict:
        if device.status == "decommissioned":
            raise ApiError("Decommissioned devices cannot ingest telemetry.", status_code=400, code="DEVICE_DECOMMISSIONED")

        recorded_at = payload.get("recorded_at") or utcnow()
        if getattr(recorded_at, "tzinfo", None) is not None:
            recorded_at = recorded_at.replace(tzinfo=None)

        offset = float(device.calibration_offset or 0.0)
        calibrated_moisture = payload.get("soil_moisture_pct")
        if calibrated_moisture is not None and offset != 0.0:
            calibrated_moisture = round(calibrated_moisture + offset, 2)

        metrics = {
            "soil_moisture_pct": calibrated_moisture,
            "soil_temp_c": payload.get("soil_temp_c"),
            "soil_ec_ds_m": payload.get("soil_ec_ds_m"),
            "soil_ph": payload.get("soil_ph"),
            "air_temp_c": payload.get("air_temp_c"),
            "humidity_pct": payload.get("humidity_pct"),
            "rainfall_mm": payload.get("rainfall_mm"),
            "water_flow_lpm": payload.get("water_flow_lpm"),
            "battery_pct": payload.get("battery_pct"),
        }

        is_anomaly, reasons, triggered_rules = IotService._evaluate_anomalies_and_rules(device, metrics, recorded_at)

        reading = IotSensorReading(
            device_id=device.id,
            farm_id=device.farm_id,
            plot_id=device.plot_id,
            recorded_at=recorded_at,
            soil_moisture_pct=metrics["soil_moisture_pct"],
            soil_temp_c=metrics["soil_temp_c"],
            soil_ec_ds_m=metrics["soil_ec_ds_m"],
            soil_ph=metrics["soil_ph"],
            air_temp_c=metrics["air_temp_c"],
            humidity_pct=metrics["humidity_pct"],
            rainfall_mm=metrics["rainfall_mm"],
            water_flow_lpm=metrics["water_flow_lpm"],
            battery_pct=metrics["battery_pct"],
            rssi_dbm=payload.get("rssi_dbm"),
            is_anomaly=is_anomaly,
            anomaly_reason="; ".join(reasons)[:300] if reasons else None,
            raw_payload_json={k: v for k, v in metrics.items() if v is not None},
        )
        db.session.add(reading)
        db.session.flush()

        for trig in triggered_rules:
            if not trig.get("in_cooldown"):
                db.session.add(
                    IotRuleAlertEvent(
                        rule_id=trig["rule_id"],
                        device_id=device.id,
                        farm_id=device.farm_id,
                        reading_id=reading.id,
                        metric_key=trig["metric_key"],
                        observed_value=trig["value"],
                        severity=trig["severity"],
                        status="open",
                        message=f"{device.name}: {trig['name']} ({trig['metric_key']}={trig['value']})"[:300],
                        triggered_at=recorded_at,
                    )
                )

        if metrics["battery_pct"] is not None:
            device.battery_pct = metrics["battery_pct"]
        if payload.get("rssi_dbm") is not None:
            device.signal_dbm = payload["rssi_dbm"]
        device.last_seen_at = recorded_at
        if device.status == "offline":
            device.status = "online"

        db.session.commit()

        from agrimind.services.iot_automation_service import IotAutomationService

        automation_executions = IotAutomationService.evaluate_triggers_for_reading(device, reading)

        data = reading.to_dict()
        data["triggered_rules"] = triggered_rules
        data["automation_executions"] = automation_executions
        return data

    @staticmethod
    def ingest_authenticated_telemetry(user: User, payload: dict) -> dict:
        device = None
        if payload.get("device_id"):
            device = db.session.get(IotDevice, payload["device_id"])
        elif payload.get("device_uid"):
            device = IotDevice.query.filter_by(device_uid=payload["device_uid"].strip()).first()
        if not device:
            raise ApiError("IoT device not found.", status_code=404, code="DEVICE_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, device.farm)
        return IotService._persist_reading(device, payload)

    @staticmethod
    def ingest_hardware_webhook(raw_device_key: str | None, payload: dict) -> dict:
        uid = (payload.get("device_uid") or "").strip()
        if not raw_device_key or not uid:
            raise ApiError("Missing X-Device-Key header or device_uid.", status_code=401, code="INVALID_DEVICE_AUTH")
        device = IotDevice.query.filter_by(device_uid=uid).first()
        if not device or not secrets.compare_digest(device.api_key_hash, _hash_device_key(raw_device_key)):
            raise ApiError("Invalid IoT device credentials.", status_code=401, code="INVALID_DEVICE_AUTH")
        return IotService._persist_reading(device, payload)

    @staticmethod
    def list_readings(
        user: User,
        page: int,
        per_page: int,
        farm_id: int | None = None,
        plot_id: int | None = None,
        device_id: int | None = None,
        anomalies_only: bool = False,
    ) -> dict:
        query = IotSensorReading.query.order_by(IotSensorReading.recorded_at.desc(), IotSensorReading.id.desc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id) or _raise_farm_missing()
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(IotSensorReading.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return {
                        "items": [],
                        "pagination": {"page": page, "per_page": per_page, "total": 0, "pages": 0},
                    }
                query = query.filter(IotSensorReading.farm_id.in_(farm_ids))
        if plot_id is not None:
            query = query.filter(IotSensorReading.plot_id == plot_id)
        if device_id is not None:
            query = query.filter(IotSensorReading.device_id == device_id)
        if anomalies_only:
            query = query.filter(IotSensorReading.is_anomaly.is_(True))
        return paginate_query(query, lambda r: r.to_dict(), page, per_page)

    @staticmethod
    def get_device_analytics(user: User, device_id: int, limit: int = 30) -> dict:
        device = db.session.get(IotDevice, device_id)
        if not device:
            raise ApiError("IoT device not found.", status_code=404, code="DEVICE_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, device.farm)

        readings = (
            IotSensorReading.query.filter_by(device_id=device.id)
            .order_by(IotSensorReading.recorded_at.desc())
            .limit(max(5, min(limit, 120)))
            .all()
        )
        ordered = list(reversed(readings))
        metric_summary = {}
        for key in (
            "soil_moisture_pct",
            "soil_temp_c",
            "soil_ec_ds_m",
            "soil_ph",
            "air_temp_c",
            "humidity_pct",
            "water_flow_lpm",
        ):
            vals = [float(getattr(r, key)) for r in ordered if getattr(r, key) is not None]
            if vals:
                metric_summary[key] = {
                    "min": round(min(vals), 2),
                    "avg": round(sum(vals) / len(vals), 2),
                    "max": round(max(vals), 2),
                    "latest": round(vals[-1], 2),
                }

        anomaly_count = sum(1 for r in ordered if r.is_anomaly)
        return {
            "device": device.to_dict(),
            "sample_count": len(ordered),
            "anomaly_count": anomaly_count,
            "anomaly_rate_pct": round((anomaly_count / len(ordered)) * 100.0, 2) if ordered else 0.0,
            "metrics": metric_summary,
            "series": [r.to_dict() for r in ordered],
        }

    @staticmethod
    def export_readings_csv(user: User, farm_id: int | None = None, device_id: int | None = None) -> str:
        data = IotService.list_readings(
            user=user, page=1, per_page=500, farm_id=farm_id, device_id=device_id
        )
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "reading_id",
                "device_uid",
                "device_name",
                "farm_id",
                "plot_id",
                "recorded_at",
                "soil_moisture_pct",
                "soil_temp_c",
                "soil_ec_ds_m",
                "soil_ph",
                "air_temp_c",
                "humidity_pct",
                "rainfall_mm",
                "water_flow_lpm",
                "battery_pct",
                "is_anomaly",
                "anomaly_reason",
            ]
        )
        for item in data["items"]:
            writer.writerow(
                [
                    item["id"],
                    item["device_uid"],
                    item["device_name"],
                    item["farm_id"],
                    item["plot_id"],
                    item["recorded_at"],
                    item["soil_moisture_pct"],
                    item["soil_temp_c"],
                    item["soil_ec_ds_m"],
                    item["soil_ph"],
                    item["air_temp_c"],
                    item["humidity_pct"],
                    item["rainfall_mm"],
                    item["water_flow_lpm"],
                    item["battery_pct"],
                    item["is_anomaly"],
                    item["anomaly_reason"] or "",
                ]
            )
        return buf.getvalue()

    @staticmethod
    def list_rules(user: User, farm_id: int | None = None) -> list[dict]:
        query = IotAlertRule.query.order_by(IotAlertRule.created_at.desc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id) or _raise_farm_missing()
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(IotAlertRule.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(IotAlertRule.farm_id.in_(farm_ids))
        return [r.to_dict() for r in query.all()]

    @staticmethod
    def create_rule(user: User, payload: dict) -> dict:
        farm, plot = IotService._validate_farm_and_plot(
            user, payload["farm_id"], payload.get("plot_id"), write=True
        )
        device_id = payload.get("device_id")
        if device_id is not None:
            dev = db.session.get(IotDevice, device_id)
            if not dev or dev.farm_id != farm.id:
                raise ApiError("IoT device does not belong to selected farm.", status_code=400, code="INVALID_DEVICE")

        rule = IotAlertRule(
            farm_id=farm.id,
            plot_id=plot.id if plot else None,
            device_id=device_id,
            created_by_id=user.id,
            name=payload["name"].strip(),
            metric_key=payload["metric_key"],
            operator=payload["operator"],
            threshold_min=payload.get("threshold_min"),
            threshold_max=payload.get("threshold_max"),
            severity=payload.get("severity", "warning"),
            cooldown_minutes=payload.get("cooldown_minutes", 60),
            is_active=True,
        )
        db.session.add(rule)
        db.session.flush()
        AuditService.log(
            action="iot.rule_created",
            entity_type="iot_alert_rule",
            entity_id=rule.id,
            actor=user,
            details={"name": rule.name, "metric_key": rule.metric_key, "operator": rule.operator},
        )
        db.session.commit()
        return rule.to_dict()

    @staticmethod
    def delete_rule(user: User, rule_id: int) -> None:
        rule = db.session.get(IotAlertRule, rule_id)
        if not rule:
            raise ApiError("IoT alert rule not found.", status_code=404, code="RULE_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, rule.farm)
        AuditService.log(
            action="iot.rule_deleted",
            entity_type="iot_alert_rule",
            entity_id=rule.id,
            actor=user,
            details={"name": rule.name},
        )
        db.session.delete(rule)
        db.session.commit()

    @staticmethod
    def ingest_batch_telemetry(user: User, device_id: int | None, device_uid: str | None, packets: list[dict]) -> dict:
        if not packets or not isinstance(packets, list) or len(packets) > 50:
            raise ApiError("Provide between 1 and 50 telemetry packets.", status_code=400, code="INVALID_BATCH")

        device = None
        if device_id:
            device = db.session.get(IotDevice, device_id)
        elif device_uid:
            device = IotDevice.query.filter_by(device_uid=device_uid.strip()).first()
        if not device:
            raise ApiError("IoT device not found.", status_code=404, code="DEVICE_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, device.farm)

        items = [IotService._persist_reading(device, pkt) for pkt in packets]
        anomaly_cnt = sum(1 for it in items if it.get("is_anomaly"))
        AuditService.log(
            action="iot.telemetry_batch_ingested",
            entity_type="iot_device",
            entity_id=device.id,
            actor=user,
            details={"count": len(items), "anomalies": anomaly_cnt},
        )
        db.session.commit()
        return {"device_id": device.id, "ingested_count": len(items), "anomaly_count": anomaly_cnt, "items": items}

    @staticmethod
    def ingest_hardware_batch(raw_device_key: str | None, device_uid: str | None, packets: list[dict]) -> dict:
        uid = (device_uid or "").strip()
        if not raw_device_key or not uid:
            raise ApiError("Missing X-Device-Key header or device_uid.", status_code=401, code="INVALID_DEVICE_AUTH")
        if not packets or not isinstance(packets, list) or len(packets) > 50:
            raise ApiError("Provide between 1 and 50 telemetry packets.", status_code=400, code="INVALID_BATCH")

        device = IotDevice.query.filter_by(device_uid=uid).first()
        if not device or not secrets.compare_digest(device.api_key_hash, _hash_device_key(raw_device_key)):
            raise ApiError("Invalid IoT device credentials.", status_code=401, code="INVALID_DEVICE_AUTH")

        items = [IotService._persist_reading(device, pkt) for pkt in packets]
        return {
            "device_id": device.id,
            "device_uid": device.device_uid,
            "ingested_count": len(items),
            "anomaly_count": sum(1 for it in items if it.get("is_anomaly")),
            "items": items,
        }

    @staticmethod
    def heartbeat_sweep(user: User, farm_id: int | None = None) -> dict:
        now = utcnow()
        query = IotDevice.query.filter(IotDevice.status == "online")
        if farm_id is not None:
            farm = db.session.get(Farm, farm_id)
            if not farm:
                _raise_farm_missing()
            FarmService._ensure_farm_write_access(user, farm)
            query = query.filter(IotDevice.farm_id == farm_id)
        else:
            accessible = IotService._accessible_farm_ids(user)
            if accessible is not None:
                if not accessible:
                    return {"checked_count": 0, "marked_offline_count": 0, "offline_device_uids": []}
                query = query.filter(IotDevice.farm_id.in_(accessible))

        devices = query.all()
        offline_uids: list[str] = []
        for dev in devices:
            threshold_sec = max(180, int(dev.sampling_interval_sec or 900) * 3)
            ref_time = dev.last_seen_at or dev.created_at
            if ref_time and (now - ref_time).total_seconds() > threshold_sec:
                dev.status = "offline"
                offline_uids.append(dev.device_uid)

        if offline_uids:
            AuditService.log(
                action="iot.heartbeat_sweep",
                entity_type="farm",
                entity_id=farm_id or 0,
                actor=user,
                details={"marked_offline_count": len(offline_uids), "offline_device_uids": offline_uids},
            )
            db.session.commit()

        return {
            "checked_count": len(devices),
            "marked_offline_count": len(offline_uids),
            "offline_device_uids": offline_uids,
        }

    @staticmethod
    def get_fleet_health(user: User, farm_id: int | None = None) -> dict:
        query = IotDevice.query
        if farm_id is not None:
            farm = db.session.get(Farm, farm_id)
            if not farm:
                _raise_farm_missing()
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(IotDevice.farm_id == farm_id)
        else:
            accessible = IotService._accessible_farm_ids(user)
            if accessible is not None:
                if not accessible:
                    return {
                        "total_devices": 0,
                        "online_count": 0,
                        "offline_count": 0,
                        "stale_online_count": 0,
                        "low_battery_count": 0,
                        "weak_signal_count": 0,
                        "avg_battery_pct": None,
                    }
                query = query.filter(IotDevice.farm_id.in_(accessible))

        devices = query.all()
        now = utcnow()
        batteries = [float(d.battery_pct) for d in devices if d.battery_pct is not None]
        stale_online = sum(
            1
            for d in devices
            if d.status == "online"
            and (d.last_seen_at or d.created_at)
            and (now - (d.last_seen_at or d.created_at)).total_seconds() > max(180, int(d.sampling_interval_sec or 900) * 3)
        )
        return {
            "total_devices": len(devices),
            "online_count": sum(1 for d in devices if d.status == "online"),
            "offline_count": sum(1 for d in devices if d.status == "offline"),
            "stale_online_count": stale_online,
            "low_battery_count": sum(1 for d in devices if d.battery_pct is not None and float(d.battery_pct) < 20.0),
            "weak_signal_count": sum(1 for d in devices if d.signal_dbm is not None and d.signal_dbm < -85),
            "avg_battery_pct": round(sum(batteries) / len(batteries), 1) if batteries else None,
        }

    @staticmethod
    def record_calibration(user: User, device_id: int, payload: dict) -> dict:
        device = db.session.get(IotDevice, device_id)
        if not device:
            raise ApiError("IoT device not found.", status_code=404, code="DEVICE_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, device.farm)

        ref_val = payload.get("reference_reading")
        meas_val = payload.get("measured_reading")
        if ref_val is None or meas_val is None:
            raise ApiError(
                "Both reference_reading and measured_reading are required.",
                status_code=400,
                code="INVALID_CALIBRATION",
            )
        ref_f = float(ref_val)
        meas_f = float(meas_val)
        computed_offset = round(ref_f - meas_f, 3)
        if abs(computed_offset) > 50.0:
            raise ApiError("Calibration offset exceeds safe +/-50 bounds.", status_code=400, code="OFFSET_OUT_OF_RANGE")

        prev_offset = float(device.calibration_offset or 0.0)
        metric_name = str(payload.get("metric_name") or "soil_moisture_pct").strip()[:50]
        device.calibration_offset = computed_offset

        log = IotDeviceCalibrationLog(
            device_id=device.id,
            farm_id=device.farm_id,
            calibrated_by_id=user.id,
            metric_name=metric_name,
            reference_reading=ref_f,
            measured_reading=meas_f,
            computed_offset=computed_offset,
            previous_offset=prev_offset,
            notes=str(payload["notes"]).strip()[:300] if payload.get("notes") else None,
            calibrated_at=utcnow(),
        )
        db.session.add(log)
        db.session.flush()
        AuditService.log(
            action="iot.device_calibrated",
            entity_type="iot_device_calibration_log",
            entity_id=log.id,
            actor=user,
            details={"device_id": device.id, "previous_offset": prev_offset, "computed_offset": computed_offset},
        )
        db.session.commit()
        data = log.to_dict()
        data["device_calibration_offset"] = float(device.calibration_offset)
        return data

    @staticmethod
    def list_calibrations(user: User, device_id: int) -> list[dict]:
        device = db.session.get(IotDevice, device_id)
        if not device:
            raise ApiError("IoT device not found.", status_code=404, code="DEVICE_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, device.farm)
        rows = (
            IotDeviceCalibrationLog.query.filter_by(device_id=device.id)
            .order_by(IotDeviceCalibrationLog.calibrated_at.desc(), IotDeviceCalibrationLog.id.desc())
            .limit(20)
            .all()
        )
        return [r.to_dict() for r in rows]

    @staticmethod
    def list_rule_alerts(user: User, farm_id: int | None = None, status: str | None = None) -> list[dict]:
        query = IotRuleAlertEvent.query
        if farm_id is not None:
            farm = db.session.get(Farm, farm_id)
            if not farm:
                _raise_farm_missing()
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(IotRuleAlertEvent.farm_id == farm_id)
        else:
            accessible = IotService._accessible_farm_ids(user)
            if accessible is not None:
                if not accessible:
                    return []
                query = query.filter(IotRuleAlertEvent.farm_id.in_(accessible))

        if status:
            query = query.filter(IotRuleAlertEvent.status == status)
        rows = query.order_by(IotRuleAlertEvent.triggered_at.desc(), IotRuleAlertEvent.id.desc()).limit(50).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def update_rule_alert_status(user: User, alert_id: int, status: str) -> dict:
        if status not in {"open", "acknowledged", "resolved"}:
            raise ApiError("Invalid alert status.", status_code=400, code="INVALID_STATUS")
        alert = db.session.get(IotRuleAlertEvent, alert_id)
        if not alert:
            raise ApiError("IoT rule alert event not found.", status_code=404, code="ALERT_NOT_FOUND")
        farm = db.session.get(Farm, alert.farm_id)
        if not farm:
            _raise_farm_missing()
        FarmService._ensure_farm_write_access(user, farm)
        alert.status = status
        alert.acknowledged_by_id = user.id
        AuditService.log(
            action="iot.rule_alert_updated",
            entity_type="iot_rule_alert_event",
            entity_id=alert.id,
            actor=user,
            details={"status": status},
        )
        db.session.commit()
        return alert.to_dict()

    @staticmethod
    def sync_edge_gateway_batch(user: User, payload: dict) -> dict:
        farm_id = payload.get("farm_id")
        if not isinstance(farm_id, int) or farm_id < 1:
            raise ApiError("Valid farm_id is required.", status_code=400, code="INVALID_FARM")
        farm = FarmRepository.get_by_id(farm_id)
        if not farm:
            _raise_farm_missing()
        FarmService._ensure_farm_write_access(user, farm)

        gateway_uid = str(payload.get("gateway_uid") or "").strip()[:64]
        batch_uid = str(payload.get("sync_batch_uid") or "").strip()[:80]
        packets = payload.get("packets") or []
        if not gateway_uid or not batch_uid or not isinstance(packets, list) or not packets:
            raise ApiError("gateway_uid, sync_batch_uid, and non-empty packets list are required.", status_code=400, code="INVALID_GATEWAY_SYNC")

        existing = IotEdgeGatewaySync.query.filter_by(sync_batch_uid=batch_uid).first()
        if existing:
            if existing.farm_id != farm.id:
                raise ApiError("sync_batch_uid belongs to another farm.", status_code=409, code="DUPLICATE_BATCH_UID")
            res = existing.to_dict()
            res["duplicate_replayed"] = True
            return res

        ingested = 0
        anomalies = 0
        rssi_vals: list[int] = []
        for pkt in packets[:100]:
            dev_uid = str(pkt.get("device_uid") or "").strip()
            dev = IotDevice.query.filter_by(device_uid=dev_uid, farm_id=farm.id).first()
            if not dev:
                continue
            saved = IotService._persist_reading(dev, pkt)
            ingested += 1
            if saved.get("is_anomaly"):
                anomalies += 1
            if saved.get("rssi_dbm") is not None:
                rssi_vals.append(int(saved["rssi_dbm"]))

        sync_rec = IotEdgeGatewaySync(
            farm_id=farm.id,
            synced_by_id=user.id,
            gateway_uid=gateway_uid,
            sync_batch_uid=batch_uid,
            packets_received=len(packets),
            packets_ingested=ingested,
            anomalies_detected=anomalies,
            avg_rssi_dbm=round(sum(rssi_vals) / len(rssi_vals)) if rssi_vals else None,
            latency_ms=payload.get("latency_ms"),
            status="completed",
            synced_at=utcnow(),
        )
        db.session.add(sync_rec)
        db.session.flush()
        AuditService.log(
            action="iot.edge_gateway_synced",
            entity_type="iot_edge_gateway_sync",
            entity_id=sync_rec.id,
            actor=user,
            details={"gateway_uid": gateway_uid, "batch_uid": batch_uid, "ingested": ingested},
        )
        db.session.commit()
        res = sync_rec.to_dict()
        res["duplicate_replayed"] = False
        return res

    @staticmethod
    def list_edge_gateway_syncs(user: User, farm_id: int | None = None) -> list[dict]:
        query = IotEdgeGatewaySync.query
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                _raise_farm_missing()
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(IotEdgeGatewaySync.farm_id == farm_id)
        else:
            accessible = IotService._accessible_farm_ids(user)
            if accessible is not None:
                if not accessible:
                    return []
                query = query.filter(IotEdgeGatewaySync.farm_id.in_(accessible))
        return [
            r.to_dict()
            for r in query.order_by(IotEdgeGatewaySync.synced_at.desc(), IotEdgeGatewaySync.id.desc()).limit(30).all()
        ]


def _raise_farm_missing():
    raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
