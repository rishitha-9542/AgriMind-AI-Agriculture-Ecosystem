"""Phase 9 Export Biosecurity, MRL Validation & Phytosanitary Certification Service."""

from __future__ import annotations

from datetime import date, timedelta
import hashlib
import json
import uuid

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.export_compliance import (
    ExportLotInspection,
    PesticideMrlTest,
    PhytosanitaryCertificate,
    PreHarvestIntervalRule,
)
from agrimind.models.user import User
from agrimind.repositories.farm_repository import PlotRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


class ExportComplianceService:
    @staticmethod
    def record_phi_spray(user: User, payload: dict) -> dict:
        plot = PlotRepository.get_by_id(payload["plot_id"])
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, plot.farm)

        spray_dt = date.fromisoformat(str(payload["spray_date"])) if isinstance(payload["spray_date"], str) else payload["spray_date"]
        phi_days = max(1, int(payload["phi_days"]))
        safe_dt = spray_dt + timedelta(days=phi_days)
        lock_status = "cleared" if date.today() >= safe_dt else "locked"

        rule = PreHarvestIntervalRule(
            farm_id=plot.farm_id,
            plot_id=plot.id,
            recorded_by_id=user.id,
            crop_name=payload.get("crop_name") or plot.current_crop or "Grapes",
            active_ingredient=payload["active_ingredient"].strip(),
            spray_date=spray_dt,
            phi_days=phi_days,
            safe_harvest_date=safe_dt,
            codex_mrl_ppm=float(payload.get("codex_mrl_ppm", 0.5)),
            eu_mrl_ppm=float(payload.get("eu_mrl_ppm", 0.1)),
            lock_status=lock_status,
        )
        db.session.add(rule)
        db.session.commit()
        return rule.to_dict()

    @staticmethod
    def list_phi_rules(user: User) -> list[dict]:
        query = PreHarvestIntervalRule.query.order_by(PreHarvestIntervalRule.safe_harvest_date.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(PreHarvestIntervalRule.farm_id.in_(farm_ids))
        rows = query.all()
        today = date.today()
        out = []
        for r in rows:
            d = r.to_dict()
            d["lock_status"] = "cleared" if today >= r.safe_harvest_date else "locked"
            out.append(d)
        return out

    @staticmethod
    def submit_mrl_test(user: User, payload: dict) -> dict:
        plot = PlotRepository.get_by_id(payload["plot_id"])
        if not plot:
            raise ApiError("Plot not found.", status_code=404, code="PLOT_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, plot.farm)

        analytes = payload.get("analytes") or []
        if not analytes:
            raise ApiError("At least one MRL analyte measurement is required.", status_code=400, code="EMPTY_ANALYTES")

        ratios = []
        evaluated = []
        for a in analytes:
            detected = max(0.0, float(a["detected_ppm"]))
            limit = max(0.0001, float(a["mrl_limit_ppm"]))
            ratio = round(detected / limit, 4)
            ratios.append(ratio)
            evaluated.append({
                "ingredient": a["ingredient"],
                "detected_ppm": detected,
                "mrl_limit_ppm": limit,
                "ratio_to_limit": ratio,
                "passed": detected <= limit,
            })

        max_ratio = max(ratios)
        result = "pass" if max_ratio <= 1.0 else "fail_exceeds_mrl"

        test_dt = date.fromisoformat(str(payload.get("tested_at") or date.today().isoformat()))
        rec = PesticideMrlTest(
            farm_id=plot.farm_id,
            plot_id=plot.id,
            submitted_by_id=user.id,
            sample_code=f"MRL-{uuid.uuid4().hex[:7].upper()}",
            laboratory_name=payload.get("laboratory_name", "NABL Residue Reference Lab"),
            target_market=payload.get("target_market", "EU_EFSA"),
            analytes_json=evaluated,
            max_ratio_to_limit=max_ratio,
            compliance_result=result,
            tested_at=test_dt,
        )
        db.session.add(rec)
        db.session.commit()
        return rec.to_dict()

    @staticmethod
    def list_mrl_tests(user: User) -> list[dict]:
        query = PesticideMrlTest.query.order_by(PesticideMrlTest.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(PesticideMrlTest.farm_id.in_(farm_ids))
        return [t.to_dict() for t in query.all()]

    @staticmethod
    def issue_phytosanitary_cert(user: User, payload: dict) -> dict:
        mrl = db.session.get(PesticideMrlTest, payload["mrl_test_id"])
        if not mrl:
            raise ApiError("MRL test record not found.", status_code=404, code="MRL_TEST_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, mrl.plot.farm)
        if mrl.compliance_result != "pass":
            raise ApiError("Cannot issue phytosanitary certificate for a failing MRL residue test.", status_code=400, code="MRL_FAILED")

        # Verify no active PHI lock remains on the plot
        active_lock = PreHarvestIntervalRule.query.filter(
            PreHarvestIntervalRule.plot_id == mrl.plot_id,
            PreHarvestIntervalRule.safe_harvest_date > date.today(),
        ).first()
        if active_lock:
            raise ApiError(
                f"Plot is under PHI lock until {active_lock.safe_harvest_date.isoformat()} for {active_lock.active_ingredient}.",
                status_code=409,
                code="PHI_LOCK_ACTIVE",
            )

        cert_no = f"PHYTO-{uuid.uuid4().hex[:8].upper()}"
        digest_payload = json.dumps(
            {
                "cert_no": cert_no,
                "farm_id": mrl.farm_id,
                "sample_code": mrl.sample_code,
                "commodity": payload["commodity"],
                "country": payload["importing_country"],
                "tonnes": float(payload["consignment_tonnes"]),
            },
            sort_keys=True,
        ).encode("utf-8")
        dossier_hash = hashlib.sha256(digest_payload).hexdigest()

        cert = PhytosanitaryCertificate(
            farm_id=mrl.farm_id,
            mrl_test_id=mrl.id,
            issued_by_id=user.id,
            certificate_no=cert_no,
            commodity=payload["commodity"].strip(),
            consignment_tonnes=float(payload["consignment_tonnes"]),
            importing_country=payload["importing_country"].strip(),
            quarantine_pest_free=bool(payload.get("quarantine_pest_free", True)),
            dossier_sha256=dossier_hash,
        )
        db.session.add(cert)
        db.session.flush()
        AuditService.log("export.phyto_issued", "phytosanitary_certificate", cert.id, actor=user, details={"cert_no": cert_no})
        db.session.commit()
        return cert.to_dict()

    @staticmethod
    def list_certificates(user: User) -> list[dict]:
        query = PhytosanitaryCertificate.query.order_by(PhytosanitaryCertificate.id.desc())
        farm_ids = IotService._accessible_farm_ids(user)
        if farm_ids is not None:
            if not farm_ids:
                return []
            query = query.filter(PhytosanitaryCertificate.farm_id.in_(farm_ids))
        return [c.to_dict() for c in query.all()]

    @staticmethod
    def record_port_inspection(user: User, cert_id: int, payload: dict) -> dict:
        cert = db.session.get(PhytosanitaryCertificate, cert_id)
        if not cert:
            raise ApiError("Phytosanitary certificate not found.", status_code=404, code="CERT_NOT_FOUND")
        FarmService._ensure_plot_write_access(user, cert.mrl_test.plot.farm)

        moisture = float(payload["moisture_pct"])
        fm = float(payload.get("foreign_matter_pct", 0.2))
        wood_ok = bool(payload.get("ispm15_wood_compliant", True))
        verdict = "cleared" if (moisture <= 14.0 and fm <= 1.0 and wood_ok) else "hold_remediate"

        insp = ExportLotInspection(
            certificate_id=cert.id,
            farm_id=cert.farm_id,
            inspector_id=user.id,
            container_seal_no=payload["container_seal_no"].strip().upper(),
            moisture_pct=moisture,
            foreign_matter_pct=fm,
            ispm15_wood_compliant=wood_ok,
            verdict=verdict,
        )
        db.session.add(insp)
        db.session.commit()
        return insp.to_dict()
