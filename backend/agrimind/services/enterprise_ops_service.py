"""Phase 6 Enterprise Multi-Farm Reporting, CSV Snapshot Exporter & Tenant Quota Service."""

import csv
import io
import uuid

from agrimind.common.constants import REPORT_CADENCES, REPORT_DOMAINS
from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.disease_intelligence import DiseaseOutbreakAlert
from agrimind.models.enterprise_ops import GeneratedReportRun, OrganizationQuota, ReportDefinition
from agrimind.models.farm import Farm, FarmPlot
from agrimind.models.finance_credit import FarmLoan
from agrimind.models.iot import IotDevice, IotSensorReading
from agrimind.models.logistics_alerts import ColdChainAlert
from agrimind.models.soil import SoilTest
from agrimind.models.user import AuditLog, User
from agrimind.models.weather import WeatherAdvisory
from agrimind.services.audit_service import AuditService


class EnterpriseOpsService:
    """Admin-scoped enterprise telemetry rollups, report runs, CSV exports, and quota controls."""

    @staticmethod
    def _ensure_quota() -> OrganizationQuota:
        quota = OrganizationQuota.query.order_by(OrganizationQuota.id.asc()).first()
        if not quota:
            quota = OrganizationQuota(
                tier_name="enterprise_standard",
                max_farms=500,
                max_plots=2500,
                max_iot_devices=5000,
                max_users=1000,
                api_rate_limit_rpm=600,
                retention_days=365,
                notes="Default enterprise capacity envelope.",
            )
            db.session.add(quota)
            db.session.flush()
        return quota

    @staticmethod
    def get_quota_status() -> dict:
        quota = EnterpriseOpsService._ensure_quota()
        usage = {
            "farms": Farm.query.count(),
            "plots": FarmPlot.query.count(),
            "iot_devices": IotDevice.query.count(),
            "users": User.query.count(),
        }
        limits = {
            "farms": quota.max_farms,
            "plots": quota.max_plots,
            "iot_devices": quota.max_iot_devices,
            "users": quota.max_users,
        }
        utilization_pct = {
            key: round((usage[key] / limit) * 100.0, 2) if limit > 0 else 0.0
            for key, limit in limits.items()
        }
        breached = [key for key, limit in limits.items() if usage[key] > limit]
        db.session.commit()
        return {
            "quota": quota.to_dict(),
            "usage": usage,
            "utilization_pct": utilization_pct,
            "breached_limits": breached,
        }

    @staticmethod
    def update_quota(user, payload: dict) -> dict:
        quota = EnterpriseOpsService._ensure_quota()
        int_fields = ("max_farms", "max_plots", "max_iot_devices", "max_users", "api_rate_limit_rpm", "retention_days")
        for field_name in int_fields:
            if field_name in payload and payload[field_name] is not None:
                val = int(payload[field_name])
                if val < 1 or val > 10_000_000:
                    raise ApiError(f"{field_name} must be between 1 and 10,000,000.", status_code=400, code="VALIDATION_ERROR")
                setattr(quota, field_name, val)

        if "tier_name" in payload and str(payload["tier_name"]).strip():
            quota.tier_name = str(payload["tier_name"]).strip()[:60]
        if "notes" in payload:
            quota.notes = str(payload["notes"] or "")[:300] or None
        quota.updated_by_id = user.id

        AuditService.log(
            "enterprise.quota_updated",
            "organization_quota",
            entity_id=str(quota.id),
            actor=user,
            details={"tier_name": quota.tier_name, "max_farms": quota.max_farms, "max_users": quota.max_users},
        )
        db.session.commit()
        return EnterpriseOpsService.get_quota_status()

    @staticmethod
    def list_definitions() -> list[dict]:
        rows = ReportDefinition.query.order_by(ReportDefinition.is_active.desc(), ReportDefinition.id.desc()).all()
        return [r.to_dict() for r in rows]

    @staticmethod
    def create_definition(user, payload: dict) -> dict:
        title = str(payload.get("title") or "").strip()
        if not title:
            raise ApiError("Report title is required.", status_code=400, code="VALIDATION_ERROR")
        domain = str(payload.get("report_domain") or "").strip().lower()
        if domain not in REPORT_DOMAINS:
            raise ApiError(f"Unsupported report_domain '{domain}'.", status_code=400, code="VALIDATION_ERROR")
        cadence = str(payload.get("cadence") or "weekly").strip().lower()
        if cadence not in REPORT_CADENCES:
            raise ApiError(f"Unsupported cadence '{cadence}'.", status_code=400, code="VALIDATION_ERROR")
        fmt = str(payload.get("output_format") or "csv").strip().lower()
        if fmt not in ("csv", "json"):
            raise ApiError("output_format must be 'csv' or 'json'.", status_code=400, code="VALIDATION_ERROR")

        code = str(payload.get("report_code") or f"RPT-{uuid.uuid4().hex[:8].upper()}").strip().upper()
        if ReportDefinition.query.filter_by(report_code=code).first():
            raise ApiError(f"Report code '{code}' already exists.", status_code=409, code="DUPLICATE_REPORT_CODE")

        defn = ReportDefinition(
            created_by_id=user.id,
            report_code=code[:40],
            title=title[:160],
            report_domain=domain,
            cadence=cadence,
            output_format=fmt,
            filter_config_json=dict(payload.get("filter_config") or {}),
            is_active=bool(payload.get("is_active", True)),
        )
        db.session.add(defn)
        db.session.flush()
        AuditService.log(
            "enterprise.report_definition_created",
            "report_definition",
            entity_id=str(defn.id),
            actor=user,
            details={"report_code": defn.report_code, "report_domain": domain},
        )
        db.session.commit()
        return defn.to_dict()

    @staticmethod
    def delete_definition(user, definition_id: int) -> dict:
        defn = db.session.get(ReportDefinition, definition_id)
        if not defn:
            raise ApiError("Report definition not found.", status_code=404, code="NOT_FOUND")
        db.session.delete(defn)
        AuditService.log(
            "enterprise.report_definition_deleted",
            "report_definition",
            entity_id=str(definition_id),
            actor=user,
        )
        db.session.commit()
        return {"deleted_id": definition_id}

    @staticmethod
    def _compile_domain_snapshot(domain: str) -> tuple[dict, list[dict]]:
        if domain == "executive_summary":
            farms_count = Farm.query.count()
            plots_count = FarmPlot.query.count()
            active_users = User.query.filter_by(is_active=True).count()
            active_alerts = WeatherAdvisory.query.filter_by(status="active").count() + DiseaseOutbreakAlert.query.filter_by(
                status="active"
            ).count()
            rows = [
                {"metric": "registered_farms", "value": farms_count},
                {"metric": "registered_plots", "value": plots_count},
                {"metric": "active_users", "value": active_users},
                {"metric": "active_weather_disease_alerts", "value": active_alerts},
                {"metric": "total_audit_events", "value": AuditLog.query.count()},
            ]
            return (
                {
                    "farms": farms_count,
                    "plots": plots_count,
                    "active_users": active_users,
                    "active_alerts": active_alerts,
                },
                rows,
            )

        if domain == "farm_compliance":
            rows = []
            for farm in Farm.query.order_by(Farm.id.asc()).limit(250).all():
                plots = FarmPlot.query.filter_by(farm_id=farm.id).count()
                soil_tests = SoilTest.query.filter_by(farm_id=farm.id).count()
                devices = IotDevice.query.filter_by(farm_id=farm.id).count()
                compliance_score = 40 + (20 if plots > 0 else 0) + (20 if soil_tests > 0 else 0) + (20 if devices > 0 else 0)
                rows.append(
                    {
                        "farm_id": farm.id,
                        "farm_name": farm.name,
                        "district": farm.district,
                        "plots_count": plots,
                        "soil_tests_count": soil_tests,
                        "iot_devices_count": devices,
                        "compliance_score_pct": compliance_score,
                    }
                )
            avg_score = round(sum(r["compliance_score_pct"] for r in rows) / len(rows), 2) if rows else 0.0
            return ({"farms_audited": len(rows), "avg_compliance_score_pct": avg_score}, rows)

        if domain == "financial_audit":
            loans = FarmLoan.query.order_by(FarmLoan.id.asc()).limit(250).all()
            rows = [
                {
                    "loan_id": ln.id,
                    "loan_code": ln.loan_code,
                    "farm_id": ln.farm_id,
                    "lender_name": ln.lender_name,
                    "principal_amount": float(ln.principal_amount),
                    "outstanding_principal": float(ln.outstanding_principal),
                    "status": ln.status,
                }
                for ln in loans
            ]
            total_outstanding = round(sum(r["outstanding_principal"] for r in rows), 2)
            return ({"loan_accounts": len(rows), "total_outstanding_principal": total_outstanding}, rows)

        if domain == "iot_reliability":
            devices = IotDevice.query.order_by(IotDevice.id.asc()).limit(250).all()
            rows = []
            for dev in devices:
                total_readings = IotSensorReading.query.filter_by(device_id=dev.id).count()
                anomalies = IotSensorReading.query.filter_by(device_id=dev.id, is_anomaly=True).count()
                rows.append(
                    {
                        "device_id": dev.id,
                        "device_uid": dev.device_uid,
                        "device_type": dev.device_type,
                        "status": dev.status,
                        "readings_count": total_readings,
                        "anomaly_count": anomalies,
                    }
                )
            online_count = sum(1 for d in devices if d.status == "online")
            return (
                {"devices_total": len(devices), "devices_online": online_count, "open_cold_chain_alerts": ColdChainAlert.query.filter_by(status="open").count()},
                rows,
            )

        if domain == "quota_utilization":
            status = EnterpriseOpsService.get_quota_status()
            rows = [
                {
                    "resource": key,
                    "used": status["usage"][key],
                    "limit": status["quota"][f"max_{key}"],
                    "utilization_pct": status["utilization_pct"][key],
                }
                for key in ("farms", "plots", "iot_devices", "users")
            ]
            return ({"tier_name": status["quota"]["tier_name"], "breached_count": len(status["breached_limits"])}, rows)

        raise ApiError(f"Unsupported report_domain '{domain}'.", status_code=400, code="VALIDATION_ERROR")

    @staticmethod
    def run_report(user, payload: dict) -> dict:
        definition_id = payload.get("definition_id")
        defn = None
        if definition_id is not None:
            defn = db.session.get(ReportDefinition, int(definition_id))
            if not defn:
                raise ApiError("Report definition not found.", status_code=404, code="NOT_FOUND")
            domain = defn.report_domain
        else:
            domain = str(payload.get("report_domain") or "executive_summary").strip().lower()
            if domain not in REPORT_DOMAINS:
                raise ApiError(f"Unsupported report_domain '{domain}'.", status_code=400, code="VALIDATION_ERROR")

        summary, rows = EnterpriseOpsService._compile_domain_snapshot(domain)
        now = utcnow()
        run = GeneratedReportRun(
            definition_id=defn.id if defn else None,
            triggered_by_id=user.id,
            report_domain=domain,
            status="completed",
            row_count=len(rows),
            summary_metrics_json=summary,
            snapshot_rows_json=rows,
            generated_at=now,
        )
        if defn:
            defn.last_run_at = now
        db.session.add(run)
        db.session.flush()
        AuditService.log(
            "enterprise.report_generated",
            "generated_report_run",
            entity_id=str(run.id),
            actor=user,
            details={"report_domain": domain, "row_count": len(rows)},
        )
        db.session.commit()
        return run.to_dict(include_rows=True)

    @staticmethod
    def list_runs(page: int, per_page: int, domain: str | None = None) -> dict:
        q = GeneratedReportRun.query
        if domain:
            q = q.filter(GeneratedReportRun.report_domain == domain.strip().lower())
        q = q.order_by(GeneratedReportRun.generated_at.desc(), GeneratedReportRun.id.desc())
        return paginate_query(q, lambda row: row.to_dict(include_rows=False), page, per_page)

    @staticmethod
    def export_run_csv(run_id: int) -> tuple[str, str]:
        run = db.session.get(GeneratedReportRun, run_id)
        if not run:
            raise ApiError("Generated report run not found.", status_code=404, code="NOT_FOUND")
        rows = run.snapshot_rows_json or []
        buf = io.StringIO()
        from agrimind.common.security import sanitize_csv_cell

        if rows:
            fieldnames = list(rows[0].keys())
            writer = csv.DictWriter(buf, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(
                [{k: sanitize_csv_cell(v) for k, v in row.items()} for row in rows]
            )
        else:
            writer = csv.writer(buf)
            writer.writerow(["metric", "value"])
            for k, v in (run.summary_metrics_json or {}).items():
                writer.writerow([sanitize_csv_cell(k), sanitize_csv_cell(v)])
        filename = f"agrimind_{run.report_domain}_run_{run.id}.csv"
        return filename, buf.getvalue()

    @staticmethod
    def list_usage_snapshots(limit: int = 20) -> list[dict]:
        from agrimind.models.enterprise_metering import TenantUsageSnapshot

        rows = (
            TenantUsageSnapshot.query.order_by(
                TenantUsageSnapshot.captured_at.desc(),
                TenantUsageSnapshot.id.desc(),
            )
            .limit(max(1, min(100, int(limit))))
            .all()
        )
        return [r.to_dict() for r in rows]

    @staticmethod
    def capture_usage_snapshot(user: User) -> dict:
        import secrets
        from agrimind.models.ai_records import CropRecommendation, DiseaseDetection
        from agrimind.models.enterprise_metering import TenantUsageSnapshot

        quota = EnterpriseOpsService._ensure_quota()
        farms_cnt = Farm.query.count()
        plots_cnt = FarmPlot.query.count()
        iot_cnt = IotDevice.query.count()
        users_cnt = User.query.count()
        ai_rec_cnt = CropRecommendation.query.count()
        dis_cnt = DiseaseDetection.query.count()
        readings_cnt = IotSensorReading.query.count()
        audit_cnt = AuditLog.query.count()

        storage_mb = round((readings_cnt * 0.002) + (audit_cnt * 0.0015) + (dis_cnt * 0.25) + 1.5, 2)
        ratios = {
            "farms": round((farms_cnt / quota.max_farms) * 100.0, 2) if quota.max_farms > 0 else 0.0,
            "plots": round((plots_cnt / quota.max_plots) * 100.0, 2) if quota.max_plots > 0 else 0.0,
            "iot_devices": round((iot_cnt / quota.max_iot_devices) * 100.0, 2) if quota.max_iot_devices > 0 else 0.0,
            "users": round((users_cnt / quota.max_users) * 100.0, 2) if quota.max_users > 0 else 0.0,
        }
        breached = [k for k, pct in ratios.items() if pct > 100.0]
        peak_pct = max(ratios.values()) if ratios else 0.0

        snap = TenantUsageSnapshot(
            quota_id=quota.id,
            captured_by_id=user.id,
            snapshot_code=f"METER-{secrets.token_hex(4).upper()}",
            tier_name=quota.tier_name,
            farms_count=farms_cnt,
            plots_count=plots_cnt,
            iot_devices_count=iot_cnt,
            users_count=users_cnt,
            ai_recommendations_count=ai_rec_cnt,
            disease_detections_count=dis_cnt,
            storage_estimate_mb=storage_mb,
            peak_utilization_pct=peak_pct,
            breached_limits_json=breached,
            captured_at=utcnow(),
        )
        db.session.add(snap)
        db.session.flush()
        AuditService.log(
            "enterprise.usage_snapshot_captured",
            "tenant_usage_snapshot",
            entity_id=str(snap.id),
            actor=user,
            details={"snapshot_code": snap.snapshot_code, "peak_utilization_pct": peak_pct, "breached": breached},
        )
        db.session.commit()
        return snap.to_dict()
