"""Phase 6 Enterprise Data Quality Diagnostics, SLA Breach Management & Compliance Export."""

from datetime import timedelta
import uuid

from agrimind.common.errors import ApiError
from agrimind.common.pagination import paginate_query
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.crop_insurance import CropInsurancePolicy
from agrimind.models.enterprise_governance import DataQualityCheckRun, SlaBreachIncident
from agrimind.models.farm import FarmPlot
from agrimind.models.finance_credit import FarmLoan
from agrimind.models.iot import IotDevice
from agrimind.models.logistics_alerts import ColdChainAlert
from agrimind.models.soil import SoilTest
from agrimind.models.user import AuditLog
from agrimind.services.audit_service import AuditService
from agrimind.services.enterprise_ops_service import EnterpriseOpsService


class EnterpriseGovernanceService:
    """Evaluates cross-domain hygiene invariants, SLA incidents, and compliance bundles."""

    @staticmethod
    def _open_incident_if_new(
        user_id: int,
        *,
        farm_id: int | None,
        category: str,
        severity: str,
        entity_type: str,
        entity_id: int,
        title: str,
        details: dict,
    ) -> bool:
        existing = SlaBreachIncident.query.filter_by(
            category=category,
            entity_type=entity_type,
            entity_id=entity_id,
            status="open",
        ).first()
        if existing:
            return False
        db.session.add(
            SlaBreachIncident(
                farm_id=farm_id,
                opened_by_id=user_id,
                incident_code=f"SLA-{uuid.uuid4().hex[:8].upper()}",
                category=category,
                severity=severity,
                entity_type=entity_type,
                entity_id=entity_id,
                title=title[:180],
                details_json=details,
                status="open",
            )
        )
        return True

    @staticmethod
    def run_diagnostics(user, scope: str = "platform", auto_open_incidents: bool = True) -> dict:
        now = utcnow()
        today = now.date()
        cutoff_48h = now - timedelta(hours=48)
        findings: list[tuple[dict, list[dict]]] = []

        # 1. Plots lacking soil test baseline
        all_plots = FarmPlot.query.all()
        tested_plot_ids = {row[0] for row in db.session.query(SoilTest.plot_id).distinct().all() if row[0]}
        untested = [p for p in all_plots if p.id not in tested_plot_ids]
        findings.append(
            (
                {
                    "check": "plots_soil_test_coverage",
                    "checked_count": len(all_plots),
                    "issue_count": len(untested),
                    "severity": "warning",
                },
                [
                    {
                        "farm_id": p.farm_id,
                        "category": "soil_test_gap",
                        "severity": "warning",
                        "entity_type": "FarmPlot",
                        "entity_id": p.id,
                        "title": f"Plot '{p.name}' lacks baseline SoilTest",
                        "details": {"plot_name": p.name, "area_acres": float(p.area_acres)},
                    }
                    for p in untested[:50]
                ],
            )
        )

        # 2. Offline or silent IoT devices (>48h silent)
        devices = IotDevice.query.filter(IotDevice.status != "decommissioned").all()
        stale_devices = [
            d
            for d in devices
            if d.status == "offline" or (d.last_seen_at is not None and d.last_seen_at < cutoff_48h)
        ]
        findings.append(
            (
                {
                    "check": "iot_device_heartbeat_sla",
                    "checked_count": len(devices),
                    "issue_count": len(stale_devices),
                    "severity": "critical" if stale_devices else "info",
                },
                [
                    {
                        "farm_id": d.farm_id,
                        "category": "iot_offline",
                        "severity": "critical",
                        "entity_type": "IotDevice",
                        "entity_id": d.id,
                        "title": f"IoT Device {d.device_uid} offline / SLA silent",
                        "details": {"device_uid": d.device_uid, "status": d.status},
                    }
                    for d in stale_devices[:50]
                ],
            )
        )

        # 3. Expired crop insurance policies still marked active
        policies = CropInsurancePolicy.query.filter_by(status="active").all()
        expired_policies = [p for p in policies if p.end_date and p.end_date < today]
        findings.append(
            (
                {
                    "check": "active_insurance_expiry_hygiene",
                    "checked_count": len(policies),
                    "issue_count": len(expired_policies),
                    "severity": "warning",
                },
                [
                    {
                        "farm_id": p.farm_id,
                        "category": "insurance_expired",
                        "severity": "warning",
                        "entity_type": "CropInsurancePolicy",
                        "entity_id": p.id,
                        "title": f"Policy {p.policy_number} expired on {p.end_date.isoformat()}",
                        "details": {"policy_number": p.policy_number, "end_date": p.end_date.isoformat()},
                    }
                    for p in expired_policies[:50]
                ],
            )
        )

        # 4. Overdue active loans past maturity date
        loans = FarmLoan.query.filter_by(status="active").all()
        overdue_loans = [ln for ln in loans if ln.maturity_date and ln.maturity_date < today and float(ln.outstanding_principal) > 0]
        findings.append(
            (
                {
                    "check": "loan_maturity_compliance",
                    "checked_count": len(loans),
                    "issue_count": len(overdue_loans),
                    "severity": "critical" if overdue_loans else "info",
                },
                [
                    {
                        "farm_id": ln.farm_id,
                        "category": "loan_overdue",
                        "severity": "critical",
                        "entity_type": "FarmLoan",
                        "entity_id": ln.id,
                        "title": f"Loan {ln.loan_code} overdue since {ln.maturity_date.isoformat()}",
                        "details": {"loan_code": ln.loan_code, "outstanding_principal": float(ln.outstanding_principal)},
                    }
                    for ln in overdue_loans[:50]
                ],
            )
        )

        # 5. Unacknowledged Cold-Chain Alerts
        open_cc = ColdChainAlert.query.filter_by(status="open").all()
        findings.append(
            (
                {
                    "check": "cold_chain_alert_acknowledgement",
                    "checked_count": ColdChainAlert.query.count(),
                    "issue_count": len(open_cc),
                    "severity": "critical" if any(c.severity == "critical" for c in open_cc) else "warning",
                },
                [
                    {
                        "farm_id": None,
                        "category": "cold_chain_unack",
                        "severity": c.severity if c.severity in ("warning", "critical") else "warning",
                        "entity_type": "ColdChainAlert",
                        "entity_id": c.id,
                        "title": f"Unacknowledged Cold-Chain Alert #{c.id} (Shipment #{c.shipment_id})",
                        "details": {"recorded_temp_c": float(c.recorded_temp_c), "target_temp_c": float(c.target_temp_c)},
                    }
                    for c in open_cc[:50]
                ],
            )
        )

        total_checked = sum(meta["checked_count"] for meta, _ in findings)
        total_issues = sum(meta["issue_count"] for meta, _ in findings)
        critical_count = 0
        opened_incidents = 0
        for _, items in findings:
            for item in items:
                if item["severity"] == "critical":
                    critical_count += 1
                if auto_open_incidents and EnterpriseGovernanceService._open_incident_if_new(user.id, **item):
                    opened_incidents += 1

        if total_checked == 0:
            score_pct = 100.0
        else:
            penalty = min(100.0, (total_issues / max(1, total_checked)) * 100.0)
            score_pct = round(max(0.0, 100.0 - penalty), 2)

        run = DataQualityCheckRun(
            executed_by_id=user.id,
            scope=scope,
            overall_score_pct=score_pct,
            total_issues_found=total_issues,
            critical_issues_count=critical_count,
            checks_breakdown_json=[meta for meta, _ in findings],
            executed_at=now,
        )
        db.session.add(run)
        db.session.flush()
        AuditService.log(
            "enterprise.governance_diagnostics_run",
            "data_quality_check_run",
            entity_id=str(run.id),
            actor=user,
            details={"overall_score_pct": score_pct, "total_issues": total_issues, "opened_incidents": opened_incidents},
        )
        db.session.commit()
        payload = run.to_dict()
        payload["opened_incidents_count"] = opened_incidents
        return payload

    @staticmethod
    def list_runs(page: int, per_page: int) -> dict:
        q = DataQualityCheckRun.query.order_by(DataQualityCheckRun.executed_at.desc(), DataQualityCheckRun.id.desc())
        return paginate_query(q, lambda r: r.to_dict(), page, per_page)

    @staticmethod
    def list_incidents(status: str | None, severity: str | None, page: int, per_page: int) -> dict:
        q = SlaBreachIncident.query
        if status:
            q = q.filter(SlaBreachIncident.status == status.strip().lower())
        if severity:
            q = q.filter(SlaBreachIncident.severity == severity.strip().lower())
        q = q.order_by(SlaBreachIncident.created_at.desc(), SlaBreachIncident.id.desc())
        return paginate_query(q, lambda row: row.to_dict(), page, per_page)

    @staticmethod
    def update_incident(user, incident_id: int, payload: dict) -> dict:
        inc = db.session.get(SlaBreachIncident, incident_id)
        if not inc:
            raise ApiError("SLA breach incident not found.", status_code=404, code="NOT_FOUND")
        new_status = str(payload.get("status") or "resolved").strip().lower()
        if new_status not in ("open", "acknowledged", "resolved"):
            raise ApiError(f"Unsupported incident status '{new_status}'.", status_code=400, code="VALIDATION_ERROR")
        inc.status = new_status
        if "resolution_notes" in payload:
            inc.resolution_notes = str(payload["resolution_notes"] or "")[:400] or None
        if new_status == "resolved":
            inc.resolved_by_id = user.id
            inc.resolved_at = utcnow()
        AuditService.log(
            "enterprise.sla_incident_updated",
            "sla_breach_incident",
            entity_id=str(inc.id),
            actor=user,
            details={"status": new_status},
        )
        db.session.commit()
        return inc.to_dict()

    @staticmethod
    def compliance_bundle() -> dict:
        latest_quality = DataQualityCheckRun.query.order_by(DataQualityCheckRun.id.desc()).first()
        open_incidents = SlaBreachIncident.query.filter(SlaBreachIncident.status != "resolved").count()
        quota_status = EnterpriseOpsService.get_quota_status()
        recent_audits = AuditLog.query.order_by(AuditLog.id.desc()).limit(10).all()
        return {
            "generated_at": utcnow().isoformat(),
            "latest_quality_run": latest_quality.to_dict() if latest_quality else None,
            "unresolved_sla_incidents": open_incidents,
            "quota_status": quota_status,
            "recent_audit_events": [a.to_dict() for a in recent_audits],
        }

    @staticmethod
    def _sanitize_csv_cell(value: object) -> str:
        text = "" if value is None else str(value)
        if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
            return f"'{text}"
        return text

    @staticmethod
    def unified_compliance_export(user) -> dict:
        from agrimind.models.carbon_ledger import CarbonCreditBatch, CarbonPracticeLog
        from agrimind.models.marketplace_invoice import MarketplaceTaxInvoice
        from agrimind.models.quality_grading import GrainQualityAssay
        from agrimind.models.supply_contracts_settlement import CooperativePoolSettlement

        base = EnterpriseGovernanceService.compliance_bundle()
        batches = CarbonCreditBatch.query.all()
        minted_tco2e = round(sum(float(b.net_credits_tco2e) for b in batches), 4)
        retired_tco2e = round(sum(float(b.net_credits_tco2e) for b in batches if b.status == "retired"), 4)
        verified_practices = CarbonPracticeLog.query.filter_by(verification_status="verified").count()

        assays = GrainQualityAssay.query.all()
        avg_assay_score = round(sum(float(a.overall_score or 0) for a in assays) / len(assays), 2) if assays else 0.0
        active_policies = CropInsurancePolicy.query.filter_by(status="active").all()
        total_sum_insured = round(sum(float(p.sum_insured) for p in active_policies), 2)
        tax_invoices = MarketplaceTaxInvoice.query.all()
        total_gst = round(sum(float(inv.total_tax_amount) for inv in tax_invoices), 2)
        pool_settlements = CooperativePoolSettlement.query.count()

        payload = {
            **base,
            "esg_carbon": {
                "verified_practices_count": verified_practices,
                "total_minted_tco2e": minted_tco2e,
                "retired_tco2e": retired_tco2e,
            },
            "quality_assurance": {
                "grain_assays_count": len(assays),
                "avg_quality_score": avg_assay_score,
            },
            "risk_and_finance": {
                "active_insurance_policies": len(active_policies),
                "total_sum_insured_inr": total_sum_insured,
                "gst_invoices_issued": len(tax_invoices),
                "total_gst_collected_inr": total_gst,
                "coop_pool_settlements_count": pool_settlements,
            },
        }
        AuditService.log(
            "enterprise.unified_compliance_exported",
            "compliance_bundle",
            entity_id="platform",
            actor=user,
            details={"minted_tco2e": minted_tco2e, "gst_invoices": len(tax_invoices)},
        )
        db.session.commit()
        return payload

    @staticmethod
    def export_compliance_bundle_csv(user) -> tuple[str, str]:
        import csv
        import io

        bundle = EnterpriseGovernanceService.unified_compliance_export(user)
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["domain", "metric", "value"])

        rows: list[tuple[str, str, object]] = [
            ("governance", "unresolved_sla_incidents", bundle["unresolved_sla_incidents"]),
            ("governance", "tier_name", bundle["quota_status"]["quota"]["tier_name"]),
            ("governance", "latest_quality_score_pct", (bundle.get("latest_quality_run") or {}).get("overall_score_pct", "N/A")),
            ("esg_carbon", "verified_practices_count", bundle["esg_carbon"]["verified_practices_count"]),
            ("esg_carbon", "total_minted_tco2e", bundle["esg_carbon"]["total_minted_tco2e"]),
            ("esg_carbon", "retired_tco2e", bundle["esg_carbon"]["retired_tco2e"]),
            ("quality_assurance", "grain_assays_count", bundle["quality_assurance"]["grain_assays_count"]),
            ("quality_assurance", "avg_quality_score", bundle["quality_assurance"]["avg_quality_score"]),
            ("risk_and_finance", "active_insurance_policies", bundle["risk_and_finance"]["active_insurance_policies"]),
            ("risk_and_finance", "total_sum_insured_inr", bundle["risk_and_finance"]["total_sum_insured_inr"]),
            ("risk_and_finance", "gst_invoices_issued", bundle["risk_and_finance"]["gst_invoices_issued"]),
            ("risk_and_finance", "total_gst_collected_inr", bundle["risk_and_finance"]["total_gst_collected_inr"]),
            ("risk_and_finance", "coop_pool_settlements_count", bundle["risk_and_finance"]["coop_pool_settlements_count"]),
        ]
        for dom, key, val in rows:
            writer.writerow(
                [
                    EnterpriseGovernanceService._sanitize_csv_cell(dom),
                    EnterpriseGovernanceService._sanitize_csv_cell(key),
                    EnterpriseGovernanceService._sanitize_csv_cell(val),
                ]
            )
        return "agrimind_unified_compliance_bundle.csv", buf.getvalue()
