"""Phase 6 Precision Field Scouting Missions & Observation Analytics Service."""

import secrets

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.field_scouting import ScoutingMission, ScoutingObservation
from agrimind.models.precision_ag import PlotGeoZone
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


class FieldScoutingService:
    @staticmethod
    def list_missions(user: User, farm_id: int | None = None, plot_id: int | None = None, status: str | None = None) -> list[dict]:
        query = ScoutingMission.query.order_by(ScoutingMission.scheduled_date.desc(), ScoutingMission.id.desc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(ScoutingMission.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(ScoutingMission.farm_id.in_(farm_ids))
        if plot_id is not None:
            query = query.filter(ScoutingMission.plot_id == plot_id)
        if status:
            query = query.filter(ScoutingMission.status == status)
        return [m.to_dict(include_observations=True) for m in query.all()]

    @staticmethod
    def create_mission(user: User, payload: dict) -> dict:
        plot = PlotRepository.get_by_id(payload["plot_id"])
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, plot.farm)

        mission = ScoutingMission(
            farm_id=plot.farm_id,
            plot_id=plot.id,
            assigned_scout_id=payload.get("assigned_scout_id") or user.id,
            created_by_id=user.id,
            mission_code=f"SCT-{secrets.token_hex(4).upper()}",
            title=payload["title"].strip(),
            target_focus=payload.get("target_focus", "pest_infestation"),
            scheduled_date=payload["scheduled_date"],
            priority=payload.get("priority", "normal"),
            status="planned",
        )
        db.session.add(mission)
        db.session.flush()
        AuditService.log(
            action="precision.scouting_mission_created",
            entity_type="scouting_mission",
            entity_id=mission.id,
            actor=user,
            details={"mission_code": mission.mission_code, "plot_id": plot.id},
        )
        db.session.commit()
        return mission.to_dict()

    @staticmethod
    def add_observation(user: User, mission_id: int, payload: dict) -> dict:
        mission = db.session.get(ScoutingMission, mission_id)
        if not mission:
            raise ApiError("Scouting mission not found.", status_code=404, code="MISSION_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, mission.farm)
        if mission.status == "signed_off":
            raise ApiError("Signed-off scouting missions cannot accept new observations.", status_code=400, code="MISSION_LOCKED")

        zone_id = payload.get("zone_id")
        if zone_id is not None:
            zone = db.session.get(PlotGeoZone, zone_id)
            if not zone or zone.plot_id != mission.plot_id:
                raise ApiError("GeoZone does not belong to mission plot.", status_code=400, code="INVALID_ZONE")

        obs = ScoutingObservation(
            mission_id=mission.id,
            zone_id=zone_id,
            recorded_by_id=user.id,
            category=payload["category"],
            severity_score=payload["severity_score"],
            affected_area_pct=payload.get("affected_area_pct", 10.0),
            latitude=payload.get("latitude"),
            longitude=payload.get("longitude"),
            recommended_intervention=payload.get("recommended_intervention"),
            notes=payload.get("notes"),
        )
        db.session.add(obs)
        if mission.status == "planned":
            mission.status = "in_progress"
        db.session.flush()
        AuditService.log(
            action="precision.scouting_observation_logged",
            entity_type="scouting_observation",
            entity_id=obs.id,
            actor=user,
            details={"mission_id": mission.id, "category": obs.category, "severity": obs.severity_score},
        )
        db.session.commit()
        return obs.to_dict()

    @staticmethod
    def submit_mission(user: User, mission_id: int, findings_summary: str | None = None) -> dict:
        mission = db.session.get(ScoutingMission, mission_id)
        if not mission:
            raise ApiError("Scouting mission not found.", status_code=404, code="MISSION_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, mission.farm)

        mission.status = "submitted"
        if findings_summary:
            mission.findings_summary = findings_summary.strip()
        AuditService.log(
            action="precision.scouting_mission_submitted",
            entity_type="scouting_mission",
            entity_id=mission.id,
            actor=user,
            details={"observations_count": mission.observations.count()},
        )
        db.session.commit()
        return mission.to_dict()

    @staticmethod
    def signoff_mission(user: User, mission_id: int, findings_summary: str | None = None) -> dict:
        mission = db.session.get(ScoutingMission, mission_id)
        if not mission:
            raise ApiError("Scouting mission not found.", status_code=404, code="MISSION_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, mission.farm)

        mission.status = "signed_off"
        mission.signed_off_by_id = user.id
        mission.signed_off_at = utcnow()
        if findings_summary:
            mission.findings_summary = findings_summary.strip()
        AuditService.log(
            action="precision.scouting_mission_signed_off",
            entity_type="scouting_mission",
            entity_id=mission.id,
            actor=user,
            details={"signed_off_by": user.id},
        )
        db.session.commit()
        return mission.to_dict()

    @staticmethod
    def get_scouting_analytics(user: User, farm_id: int | None = None) -> dict:
        missions = FieldScoutingService.list_missions(user, farm_id=farm_id)
        total = len(missions)
        signed_off = sum(1 for m in missions if m["status"] == "signed_off")
        all_obs = [obs for m in missions for obs in m.get("observations", [])]
        high_sev = [o for o in all_obs if o["severity_score"] >= 4]
        by_category: dict[str, int] = {}
        for o in all_obs:
            cat = o["category"]
            by_category[cat] = by_category.get(cat, 0) + 1

        return {
            "total_missions": total,
            "signed_off_missions": signed_off,
            "total_observations": len(all_obs),
            "high_severity_findings": len(high_sev),
            "mean_severity_score": round(
                sum(o["severity_score"] for o in all_obs) / len(all_obs), 2
            )
            if all_obs
            else 0.0,
            "findings_by_category": by_category,
        }
