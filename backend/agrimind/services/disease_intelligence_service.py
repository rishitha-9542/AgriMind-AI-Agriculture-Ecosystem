"""Phase 6 Regional Disease Outbreak & Anti-Resistance Spray Intelligence Service."""

from pathlib import Path
import sys

from sqlalchemy.orm.attributes import flag_modified

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.ai_records import DiseaseDetection
from agrimind.models.disease_intelligence import DiseaseOutbreakAlert, PreventiveSprayProtocol
from agrimind.models.farm import Farm
from agrimind.models.user import User
from agrimind.models.weather import WeatherObservation
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService

PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.inference.disease_intelligence import (  # noqa: E402
    compute_epidemic_risk_index,
    generate_frac_rotation_schedule,
)


class DiseaseIntelligenceService:
    @staticmethod
    def list_outbreaks(user: User, district: str | None = None, status: str | None = None) -> list[dict]:
        query = DiseaseOutbreakAlert.query.order_by(
            DiseaseOutbreakAlert.epidemic_risk_score.desc(), DiseaseOutbreakAlert.created_at.desc()
        )
        if district:
            query = query.filter(DiseaseOutbreakAlert.district.ilike(f"%{district.strip()}%"))
        if status:
            query = query.filter(DiseaseOutbreakAlert.status == status)
        return [item.to_dict() for item in query.all()]

    @staticmethod
    def create_outbreak_alert(user: User, payload: dict) -> dict:
        farm_id = payload.get("farm_id")
        avg_humid = 70.0
        avg_temp = 25.0
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_write_access(user, farm)
            latest_wx = (
                WeatherObservation.query.filter_by(farm_id=farm.id)
                .order_by(WeatherObservation.observed_date.desc())
                .first()
            )
            if latest_wx:
                avg_humid = float(latest_wx.humidity_pct)
                avg_temp = (float(latest_wx.temp_min_c) + float(latest_wx.temp_max_c)) / 2.0

        idx = compute_epidemic_risk_index(
            disease_name=payload["disease_name"],
            confirmed_cases=payload.get("confirmed_cases_count", 1),
            avg_humidity_pct=avg_humid,
            avg_temp_c=avg_temp,
        )

        summary = payload.get("advisory_summary") or (
            f"Regional alert for {payload['disease_name']} on {payload['crop_name']} in {payload['district']} "
            f"(pathogen: {idx['pathogen']}; risk={idx['epidemic_risk_score']}/100)."
        )

        alert = DiseaseOutbreakAlert(
            farm_id=farm_id,
            detected_by_id=user.id,
            district=payload["district"].strip(),
            state=payload["state"].strip(),
            crop_name=payload["crop_name"].strip(),
            disease_name=payload["disease_name"].strip(),
            confirmed_cases_count=payload.get("confirmed_cases_count", 1),
            epidemic_risk_score=idx["epidemic_risk_score"],
            weather_risk_factor=idx["weather_risk_factor"],
            severity_tier=idx["severity_tier"],
            status="active",
            advisory_summary=summary,
        )
        db.session.add(alert)
        db.session.flush()
        AuditService.log(
            action="ai.outbreak_alert_created",
            entity_type="disease_outbreak_alert",
            entity_id=alert.id,
            actor=user,
            details={"district": alert.district, "disease": alert.disease_name, "score": idx["epidemic_risk_score"]},
        )
        db.session.commit()
        return alert.to_dict()

    @staticmethod
    def scan_farm_district_outbreaks(user: User, farm_id: int) -> dict:
        farm = FarmRepository.get_by_id(farm_id)
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, farm)

        # Aggregate non-healthy DiseaseDetection records across farms in same district
        district_farms = Farm.query.filter(Farm.district == farm.district).all()
        district_farm_ids = [f.id for f in district_farms]
        scans = (
            DiseaseDetection.query.filter(
                DiseaseDetection.farm_id.in_(district_farm_ids),
                DiseaseDetection.severity_level != "healthy",
            ).all()
            if district_farm_ids
            else []
        )

        counts: dict[str, int] = {}
        for scan in scans:
            key = scan.predicted_disease or "Unknown Lesion"
            counts[key] = counts.get(key, 0) + 1

        latest_wx = (
            WeatherObservation.query.filter_by(farm_id=farm.id)
            .order_by(WeatherObservation.observed_date.desc())
            .first()
        )
        avg_h = float(latest_wx.humidity_pct) if latest_wx else 74.0
        avg_t = (
            (float(latest_wx.temp_min_c) + float(latest_wx.temp_max_c)) / 2.0 if latest_wx else 25.0
        )

        created_alerts = []
        for disease_label, case_count in counts.items():
            idx = compute_epidemic_risk_index(
                disease_name=disease_label,
                confirmed_cases=case_count,
                avg_humidity_pct=avg_h,
                avg_temp_c=avg_t,
            )
            alert = DiseaseOutbreakAlert(
                farm_id=farm.id,
                detected_by_id=user.id,
                district=farm.district,
                state=farm.state,
                crop_name=farm.plots.first().current_crop if farm.plots.first() and farm.plots.first().current_crop else "Mixed Crops",
                disease_name=disease_label,
                confirmed_cases_count=case_count,
                epidemic_risk_score=idx["epidemic_risk_score"],
                weather_risk_factor=idx["weather_risk_factor"],
                severity_tier=idx["severity_tier"],
                status="active",
                advisory_summary=(
                    f"Auto-scanned {case_count} positive case(s) in {farm.district}. "
                    f"Weather factor {idx['weather_risk_factor']}x."
                ),
            )
            db.session.add(alert)
            created_alerts.append(alert)

        if created_alerts:
            db.session.commit()

        return {
            "farm_id": farm.id,
            "district": farm.district,
            "scanned_positive_cases": len(scans),
            "generated_alerts": [a.to_dict() for a in created_alerts],
        }

    @staticmethod
    def update_outbreak_status(user: User, alert_id: int, status: str) -> dict:
        alert = db.session.get(DiseaseOutbreakAlert, alert_id)
        if not alert:
            raise ApiError("Outbreak alert not found.", status_code=404, code="OUTBREAK_NOT_FOUND")
        if alert.farm:
            FarmService._ensure_farm_write_access(user, alert.farm)
        alert.status = status
        AuditService.log(
            action="ai.outbreak_status_updated",
            entity_type="disease_outbreak_alert",
            entity_id=alert.id,
            actor=user,
            details={"status": status},
        )
        db.session.commit()
        return alert.to_dict()

    @staticmethod
    def list_protocols(user: User, farm_id: int | None = None) -> list[dict]:
        query = PreventiveSprayProtocol.query.order_by(PreventiveSprayProtocol.created_at.desc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(PreventiveSprayProtocol.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(PreventiveSprayProtocol.farm_id.in_(farm_ids))
        return [p.to_dict() for p in query.all()]

    @staticmethod
    def generate_protocol(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        plot_id = payload.get("plot_id")
        if plot_id is not None:
            plot = PlotRepository.get_by_id(plot_id)
            if not plot or plot.farm_id != farm.id:
                raise ApiError("Plot does not belong to selected farm.", status_code=400, code="INVALID_PLOT")

        latest_wx = (
            WeatherObservation.query.filter_by(farm_id=farm.id)
            .order_by(WeatherObservation.observed_date.desc())
            .first()
        )
        spray_window = latest_wx.spray_window_status if latest_wx else "optimal"

        schedule = generate_frac_rotation_schedule(payload["target_disease"], spray_window_status=spray_window)
        proto_name = (
            payload.get("protocol_name")
            or f"FRAC Anti-Resistance Plan: {payload['target_disease']} ({payload['crop_name']})"
        )
        proto = PreventiveSprayProtocol(
            farm_id=farm.id,
            plot_id=plot_id,
            outbreak_alert_id=payload.get("outbreak_alert_id"),
            created_by_id=user.id,
            crop_name=payload["crop_name"].strip(),
            target_disease=payload["target_disease"].strip(),
            protocol_name=proto_name[:160],
            application_steps_json=schedule["steps"],
            frac_codes_used_json=schedule["frac_codes_used"],
            spray_window_status=spray_window,
            completed_steps_count=0,
            total_steps_count=schedule["total_steps_count"],
            status="planned",
        )
        db.session.add(proto)
        db.session.flush()
        AuditService.log(
            action="ai.spray_protocol_generated",
            entity_type="preventive_spray_protocol",
            entity_id=proto.id,
            actor=user,
            details={"farm_id": farm.id, "target_disease": proto.target_disease, "frac_codes": proto.frac_codes_used_json},
        )
        db.session.commit()
        return proto.to_dict()

    @staticmethod
    def advance_protocol_step(user: User, protocol_id: int) -> dict:
        proto = db.session.get(PreventiveSprayProtocol, protocol_id)
        if not proto:
            raise ApiError("Preventive spray protocol not found.", status_code=404, code="PROTOCOL_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, proto.farm)

        steps = [dict(s) for s in (proto.application_steps_json or [])]
        for step in steps:
            if not step.get("completed"):
                step["completed"] = True
                break
        completed_count = sum(1 for s in steps if s.get("completed"))
        proto.application_steps_json = steps
        flag_modified(proto, "application_steps_json")
        proto.completed_steps_count = completed_count
        proto.status = "completed" if completed_count >= len(steps) else "in_progress"

        AuditService.log(
            action="ai.spray_protocol_step_completed",
            entity_type="preventive_spray_protocol",
            entity_id=proto.id,
            actor=user,
            details={"completed_steps": completed_count, "total_steps": len(steps)},
        )
        db.session.commit()
        return proto.to_dict()
