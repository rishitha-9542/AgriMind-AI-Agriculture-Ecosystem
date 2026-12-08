"""Phase 6 Executive Intelligence Pulse across IoT, Climate, Operations, Carbon, Quality & Finance."""

from agrimind.models.carbon_ledger import CarbonPracticeLog
from agrimind.models.crop_insurance import CropInsurancePolicy
from agrimind.models.crop_rotation import CropRotationPlan
from agrimind.models.disease_intelligence import DiseaseOutbreakAlert
from agrimind.models.field_operations import FieldTask, HarvestReadinessCheck
from agrimind.models.field_scouting import ScoutingMission
from agrimind.models.iot import IotDevice, IotSensorReading
from agrimind.models.irrigation import WaterConsumptionLog
from agrimind.models.mobile_field import FieldQuickCapture
from agrimind.models.notifications import Notification
from agrimind.models.precision_ag import VariableRatePrescription
from agrimind.models.quality_grading import GrainQualityAssay, ProcessingBatchRun
from agrimind.models.supply_contracts import ForwardContract
from agrimind.models.warehouse_traceability import WarehouseStorageLot
from agrimind.models.weather import WeatherAdvisory
from agrimind.services.iot_service import IotService


class ExecutivePulseService:
    """Aggregates live operational indicators across all Phase 6 AgriMind modules."""

    @staticmethod
    def _scope_query(query, model_cls, accessible_farms: list[int] | None):
        if accessible_farms is None:
            return query
        if not accessible_farms:
            return query.filter(False)
        return query.filter(model_cls.farm_id.in_(accessible_farms))

    @staticmethod
    def compute_phase6_kpis(user) -> dict:
        accessible = IotService._accessible_farm_ids(user)

        devices = ExecutivePulseService._scope_query(IotDevice.query, IotDevice, accessible).all()
        advisories_active = ExecutivePulseService._scope_query(
            WeatherAdvisory.query.filter_by(status="active"), WeatherAdvisory, accessible
        ).count()
        rotation_plans = ExecutivePulseService._scope_query(
            CropRotationPlan.query, CropRotationPlan, accessible
        ).count()
        scouting_missions = ExecutivePulseService._scope_query(
            ScoutingMission.query, ScoutingMission, accessible
        ).count()
        vra_maps = ExecutivePulseService._scope_query(
            VariableRatePrescription.query, VariableRatePrescription, accessible
        ).count()
        active_policies = ExecutivePulseService._scope_query(
            CropInsurancePolicy.query.filter_by(status="active"), CropInsurancePolicy, accessible
        ).count()
        storage_lots = ExecutivePulseService._scope_query(
            WarehouseStorageLot.query, WarehouseStorageLot, accessible
        ).count()

        carbon_logs = ExecutivePulseService._scope_query(
            CarbonPracticeLog.query, CarbonPracticeLog, accessible
        ).all()
        net_tco2e = round(sum(float(c.net_verified_tonnes) for c in carbon_logs), 3)

        open_tasks = ExecutivePulseService._scope_query(
            FieldTask.query.filter(FieldTask.status.in_(("scheduled", "in_progress"))), FieldTask, accessible
        ).count()

        assays = ExecutivePulseService._scope_query(
            GrainQualityAssay.query, GrainQualityAssay, accessible
        ).all()
        passed_assays = sum(1 for a in assays if a.passed_certification)
        assay_pass_pct = round((passed_assays / len(assays)) * 100.0, 1) if assays else 100.0

        unread_notifications = Notification.query.filter_by(
            user_id=user.id, is_archived=False, is_read=False
        ).count()
        mobile_captures = FieldQuickCapture.query.filter_by(user_id=user.id).count()
        open_contracts = ForwardContract.query.filter(
            ForwardContract.status.in_(("open", "accepted", "partially_fulfilled"))
        ).count()
        active_outbreaks = DiseaseOutbreakAlert.query.filter_by(status="active").count()

        return {
            "iot_devices_total": len(devices),
            "iot_online_count": sum(1 for d in devices if d.status == "online"),
            "active_weather_advisories": advisories_active,
            "active_outbreak_alerts": active_outbreaks,
            "crop_rotation_plans": rotation_plans,
            "vra_prescriptions": vra_maps,
            "scouting_missions": scouting_missions,
            "active_insurance_policies": active_policies,
            "storage_lots_total": storage_lots,
            "open_forward_contracts": open_contracts,
            "carbon_net_tco2e": net_tco2e,
            "open_field_tasks": open_tasks,
            "quality_assays_total": len(assays),
            "quality_pass_rate_pct": assay_pass_pct,
            "unread_notifications": unread_notifications,
            "mobile_synced_captures": mobile_captures,
        }

    @staticmethod
    def build_executive_insights(user) -> dict:
        """Compile actionable cross-domain diagnostics, assay breakdown, and harvest readiness signals."""
        accessible = IotService._accessible_farm_ids(user)
        kpis = ExecutivePulseService.compute_phase6_kpis(user)

        anomalies_count = ExecutivePulseService._scope_query(
            IotSensorReading.query.filter(IotSensorReading.is_anomaly.is_(True)),
            IotSensorReading,
            accessible,
        ).count()
        water_logs = ExecutivePulseService._scope_query(
            WaterConsumptionLog.query, WaterConsumptionLog, accessible
        ).all()
        total_water_liters = round(sum(float(w.volume_liters) for w in water_logs), 2)

        harvest_checks = (
            ExecutivePulseService._scope_query(HarvestReadinessCheck.query, HarvestReadinessCheck, accessible)
            .order_by(HarvestReadinessCheck.id.desc())
            .limit(10)
            .all()
        )
        processing_runs = ExecutivePulseService._scope_query(
            ProcessingBatchRun.query, ProcessingBatchRun, accessible
        ).all()
        avg_milling_yield = (
            round(sum(float(r.recovery_yield_pct) for r in processing_runs) / len(processing_runs), 2)
            if processing_runs
            else 0.0
        )

        assays = ExecutivePulseService._scope_query(GrainQualityAssay.query, GrainQualityAssay, accessible).all()
        grade_distribution: dict[str, int] = {}
        for row in assays:
            grade_distribution[row.computed_grade] = grade_distribution.get(row.computed_grade, 0) + 1

        recommendations = []
        if kpis["active_weather_advisories"] > 0:
            recommendations.append(
                {
                    "domain": "weather",
                    "priority": "high",
                    "action": f"Review {kpis['active_weather_advisories']} active weather advisory hazard(s) before field spraying.",
                    "route": "/weather",
                }
            )
        if anomalies_count > 0:
            recommendations.append(
                {
                    "domain": "iot",
                    "priority": "high",
                    "action": f"Inspect {anomalies_count} flagged IoT sensor anomalies in telemetry hub.",
                    "route": "/iot",
                }
            )
        if kpis["open_field_tasks"] > 0:
            recommendations.append(
                {
                    "domain": "operations",
                    "priority": "medium",
                    "action": f"Complete {kpis['open_field_tasks']} scheduled field crew work order(s).",
                    "route": "/operations/tasks",
                }
            )
        if not recommendations:
            recommendations.append(
                {
                    "domain": "sustainability",
                    "priority": "low",
                    "action": "Log regenerative cover cropping or no-till practices to grow verified carbon credits.",
                    "route": "/sustainability/carbon",
                }
            )

        return {
            "kpis": kpis,
            "telemetry_anomalies_total": anomalies_count,
            "water_applied_liters_total": total_water_liters,
            "avg_milling_recovery_pct": avg_milling_yield,
            "assay_grade_distribution": grade_distribution,
            "recent_harvest_checks": [h.to_dict() for h in harvest_checks],
            "recommendations": recommendations,
        }
