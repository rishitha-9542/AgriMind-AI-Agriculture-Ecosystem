"""Phase 7A Multivariate Agronomic Anomaly Detection Service."""

from __future__ import annotations

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.ai_monitoring import AgronomicAnomalyFlag
from agrimind.models.ai_records import DiseaseDetection
from agrimind.models.farm import Farm
from agrimind.models.irrigation import WaterConsumptionLog
from agrimind.models.soil import SoilTest
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService
from ml.inference.agronomic_anomaly import detect_metric_anomalies

VALID_ANOMALY_STATUS = {"open", "acknowledged", "resolved"}


class AgronomicAnomalyService:
    """Scans soil, irrigation, and disease time-series for multivariate statistical anomalies."""

    @staticmethod
    def scan_farm(user, farm_id: int) -> dict:
        farm = db.session.get(Farm, farm_id)
        if farm is None:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        soil_rows = SoilTest.query.filter_by(farm_id=farm.id).order_by(SoilTest.sample_date.asc()).all()
        water_rows = (
            WaterConsumptionLog.query.filter_by(farm_id=farm.id)
            .order_by(WaterConsumptionLog.irrigated_date.asc())
            .all()
        )
        disease_rows = (
            DiseaseDetection.query.filter_by(farm_id=farm.id)
            .order_by(DiseaseDetection.created_at.asc())
            .all()
        )

        candidates = []
        candidates.extend(
            detect_metric_anomalies(
                [{"plot_id": r.plot_id, "value": float(r.ec_ds_m)} for r in soil_rows if r.ec_ds_m is not None],
                metric_name="soil_ec_ds_m",
                domain="soil",
                unit="dS/m",
            )
        )
        candidates.extend(
            detect_metric_anomalies(
                [{"plot_id": r.plot_id, "value": float(r.nitrogen_kg_ha)} for r in soil_rows],
                metric_name="soil_nitrogen_kg_ha",
                domain="soil",
                unit="kg/ha",
            )
        )
        candidates.extend(
            detect_metric_anomalies(
                [{"plot_id": r.plot_id, "value": float(r.volume_liters)} for r in water_rows],
                metric_name="irrigation_volume_liters",
                domain="irrigation",
                unit="L",
            )
        )
        candidates.extend(
            detect_metric_anomalies(
                [{"plot_id": r.plot_id, "value": float(r.affected_area_pct)} for r in disease_rows],
                metric_name="leaf_lesion_pct",
                domain="disease",
                unit="%",
            )
        )

        created = []
        for item in candidates:
            existing = AgronomicAnomalyFlag.query.filter_by(
                farm_id=farm.id,
                domain=item["domain"],
                metric_name=item["metric_name"],
                observed_value=item["observed_value"],
                status="open",
            ).first()
            if existing is not None:
                continue

            flag = AgronomicAnomalyFlag(
                farm_id=farm.id,
                plot_id=item.get("plot_id"),
                detected_by_id=user.id,
                domain=item["domain"],
                metric_name=item["metric_name"],
                observed_value=item["observed_value"],
                baseline_mean=item["baseline_mean"],
                z_score=item["z_score"],
                severity=item["severity"],
                status="open",
                summary=item["summary"],
            )
            db.session.add(flag)
            db.session.flush()
            created.append(flag)

        AuditService.log(
            action="ai.anomalies.scanned",
            entity_type="farm",
            entity_id=farm.id,
            actor=user,
            details={"new_anomalies": len(created)},
        )
        db.session.commit()

        return {
            "farm_id": farm.id,
            "farm_name": farm.name,
            "series_inspected": {
                "soil_tests": len(soil_rows),
                "water_logs": len(water_rows),
                "disease_scans": len(disease_rows),
            },
            "new_flags_created": len(created),
            "flags": [f.to_dict() for f in created],
        }

    @staticmethod
    def list_anomalies(user, farm_id: int | None = None, status: str | None = None) -> list[dict]:
        query = AgronomicAnomalyFlag.query
        accessible = IotService._accessible_farm_ids(user)
        if farm_id is not None:
            farm = db.session.get(Farm, farm_id)
            if farm is None:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(AgronomicAnomalyFlag.farm_id == farm_id)
        elif accessible is not None:
            if not accessible:
                return []
            query = query.filter(AgronomicAnomalyFlag.farm_id.in_(accessible))

        if status:
            query = query.filter(AgronomicAnomalyFlag.status == status)

        rows = query.order_by(AgronomicAnomalyFlag.created_at.desc(), AgronomicAnomalyFlag.id.desc()).limit(50).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def update_status(user, anomaly_id: int, status: str) -> dict:
        if status not in VALID_ANOMALY_STATUS:
            raise ApiError("Invalid anomaly status.", status_code=400, code="INVALID_STATUS")
        flag = db.session.get(AgronomicAnomalyFlag, anomaly_id)
        if flag is None:
            raise ApiError("Anomaly flag not found.", status_code=404, code="ANOMALY_NOT_FOUND")
        farm = db.session.get(Farm, flag.farm_id)
        if farm is None:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        flag.status = status
        AuditService.log(
            action="ai.anomaly.status_updated",
            entity_type="agronomic_anomaly_flag",
            entity_id=flag.id,
            actor=user,
            details={"status": status},
        )
        db.session.commit()
        return flag.to_dict()
