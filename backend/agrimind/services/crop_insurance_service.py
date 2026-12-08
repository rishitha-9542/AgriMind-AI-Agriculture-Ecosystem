"""Phase 6 Crop Insurance Policies, Parametric Weather Trigger Check & Claim Settlement Service."""

import secrets

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.base import utcnow
from agrimind.models.crop_insurance import CropInsurancePolicy, InsuranceClaim
from agrimind.models.finance import FinanceTransaction
from agrimind.models.user import User
from agrimind.models.weather import WeatherAdvisory, WeatherObservation
from agrimind.repositories.farm_repository import FarmRepository, PlotRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService
from agrimind.services.iot_service import IotService


class CropInsuranceService:
    @staticmethod
    def list_policies(user: User, farm_id: int | None = None) -> list[dict]:
        query = CropInsurancePolicy.query.order_by(CropInsurancePolicy.created_at.desc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(CropInsurancePolicy.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(CropInsurancePolicy.farm_id.in_(farm_ids))
        return [p.to_dict() for p in query.all()]

    @staticmethod
    def create_policy(user: User, payload: dict) -> dict:
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        plot_id = payload.get("plot_id")
        if plot_id is not None:
            plot = PlotRepository.get_by_id(plot_id)
            if not plot or plot.farm_id != farm.id:
                raise ApiError("Plot does not belong to selected farm.", status_code=400, code="INVALID_PLOT")

        total_prem = float(payload["premium_amount"])
        farmer_share = float(payload["farmer_premium_share"])
        subsidy = round(max(0.0, total_prem - farmer_share), 2)

        policy = CropInsurancePolicy(
            farm_id=farm.id,
            plot_id=plot_id,
            created_by_id=user.id,
            policy_number=f"POL-{secrets.token_hex(4).upper()}",
            insurer_name=payload["insurer_name"].strip(),
            scheme_name=payload["scheme_name"].strip(),
            crop_name=payload["crop_name"].strip(),
            coverage_type=payload.get("coverage_type", "comprehensive"),
            sum_insured=payload["sum_insured"],
            premium_amount=total_prem,
            farmer_premium_share=farmer_share,
            subsidy_amount=subsidy,
            threshold_rainfall_deficit_pct=payload.get("threshold_rainfall_deficit_pct", 30.0),
            start_date=payload["start_date"],
            end_date=payload["end_date"],
            status="active",
        )
        db.session.add(policy)
        db.session.flush()
        AuditService.log(
            action="finance.insurance_policy_enrolled",
            entity_type="crop_insurance_policy",
            entity_id=policy.id,
            actor=user,
            details={"policy_number": policy.policy_number, "sum_insured": float(policy.sum_insured)},
        )
        db.session.commit()
        return policy.to_dict()

    @staticmethod
    def check_parametric_trigger(user: User, policy_id: int) -> dict:
        policy = db.session.get(CropInsurancePolicy, policy_id)
        if not policy:
            raise ApiError("Insurance policy not found.", status_code=404, code="POLICY_NOT_FOUND")
        FarmService._ensure_farm_read_access(user, policy.farm)

        obs = WeatherObservation.query.filter(
            WeatherObservation.farm_id == policy.farm_id,
            WeatherObservation.observed_date >= policy.start_date,
            WeatherObservation.observed_date <= policy.end_date,
        ).all()
        advisories = WeatherAdvisory.query.filter(
            WeatherAdvisory.farm_id == policy.farm_id,
            WeatherAdvisory.valid_from >= policy.start_date,
        ).all()

        # Benchmark rainfall norm = 4.0 mm/day over observed days
        total_rain = sum(float(o.rainfall_mm) for o in obs)
        benchmark_rain = max(20.0, len(obs) * 4.0) if obs else 60.0
        deficit_pct = round(max(0.0, ((benchmark_rain - total_rain) / benchmark_rain) * 100.0), 2) if obs else 0.0

        severe_wx = [a for a in advisories if a.severity == "critical"]
        eligible = deficit_pct >= float(policy.threshold_rainfall_deficit_pct) or len(severe_wx) > 0
        suggested_loss_pct = round(min(85.0, max(deficit_pct * 0.8, len(severe_wx) * 25.0)), 1)

        return {
            "policy_id": policy.id,
            "policy_number": policy.policy_number,
            "observed_weather_days": len(obs),
            "observed_rainfall_mm": round(total_rain, 2),
            "computed_rainfall_deficit_pct": deficit_pct,
            "policy_trigger_threshold_pct": float(policy.threshold_rainfall_deficit_pct),
            "critical_weather_advisories": len(severe_wx),
            "parametric_trigger_met": eligible,
            "recommended_claim_loss_pct": suggested_loss_pct if eligible else 0.0,
        }

    @staticmethod
    def list_claims(user: User, farm_id: int | None = None, policy_id: int | None = None) -> list[dict]:
        query = InsuranceClaim.query.order_by(InsuranceClaim.created_at.desc())
        if farm_id is not None:
            farm = FarmRepository.get_by_id(farm_id)
            if not farm:
                raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
            FarmService._ensure_farm_read_access(user, farm)
            query = query.filter(InsuranceClaim.farm_id == farm_id)
        else:
            farm_ids = IotService._accessible_farm_ids(user)
            if farm_ids is not None:
                if not farm_ids:
                    return []
                query = query.filter(InsuranceClaim.farm_id.in_(farm_ids))
        if policy_id is not None:
            query = query.filter(InsuranceClaim.policy_id == policy_id)
        return [c.to_dict() for c in query.all()]

    @staticmethod
    def file_claim(user: User, payload: dict) -> dict:
        policy = db.session.get(CropInsurancePolicy, payload["policy_id"])
        if not policy:
            raise ApiError("Insurance policy not found.", status_code=404, code="POLICY_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, policy.farm)

        loss_pct = float(payload["estimated_yield_loss_pct"])
        claim_amount = round(float(policy.sum_insured) * (loss_pct / 100.0), 2)

        claim = InsuranceClaim(
            policy_id=policy.id,
            farm_id=policy.farm_id,
            weather_advisory_id=payload.get("weather_advisory_id"),
            filed_by_id=user.id,
            claim_number=f"CLM-{secrets.token_hex(4).upper()}",
            loss_cause=payload["loss_cause"],
            incident_date=payload["incident_date"],
            estimated_yield_loss_pct=loss_pct,
            claim_amount=claim_amount,
            status="submitted",
            assessment_notes=payload.get("assessment_notes"),
        )
        db.session.add(claim)
        db.session.flush()
        AuditService.log(
            action="finance.insurance_claim_filed",
            entity_type="insurance_claim",
            entity_id=claim.id,
            actor=user,
            details={"claim_number": claim.claim_number, "claim_amount": claim_amount},
        )
        db.session.commit()
        return claim.to_dict()

    @staticmethod
    def transition_claim(user: User, claim_id: int, payload: dict) -> dict:
        claim = db.session.get(InsuranceClaim, claim_id)
        if not claim:
            raise ApiError("Insurance claim not found.", status_code=404, code="CLAIM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, claim.farm)

        target_status = payload["status"]
        payout = payload.get("approved_payout")
        if payout is not None:
            claim.approved_payout = min(float(claim.policy.sum_insured), float(payout))
        elif target_status in {"approved", "paid"} and claim.approved_payout is None:
            claim.approved_payout = float(claim.claim_amount)

        if payload.get("assessment_notes"):
            claim.assessment_notes = payload["assessment_notes"]

        claim.status = target_status
        if target_status == "paid":
            claim.settled_at = utcnow()
            claim.policy.status = "claimed"
            if claim.finance_tx_id is None:
                tx = FinanceTransaction(
                    farm_id=claim.farm_id,
                    plot_id=claim.policy.plot_id,
                    recorded_by_id=user.id,
                    ledger_code=f"INS-{secrets.token_hex(4).upper()}",
                    entry_type="income",
                    category="subsidy",
                    crop_name=claim.policy.crop_name,
                    transaction_date=utcnow().date(),
                    amount=claim.approved_payout or claim.claim_amount,
                    payment_method="bank_transfer",
                    counterparty=claim.policy.insurer_name,
                    reference_no=claim.claim_number,
                    description=f"Crop insurance settlement ({claim.loss_cause}) for {claim.policy.policy_number}",
                )
                db.session.add(tx)
                db.session.flush()
                claim.finance_tx_id = tx.id

        AuditService.log(
            action=f"finance.insurance_claim_{target_status}",
            entity_type="insurance_claim",
            entity_id=claim.id,
            actor=user,
            details={"status": target_status, "approved_payout": float(claim.approved_payout or 0)},
        )
        db.session.commit()
        return claim.to_dict()

    @staticmethod
    def run_farm_parametric_audit(user: User, farm_id: int, auto_file_claims: bool = False) -> dict:
        from agrimind.models.weather import MicroclimateThresholdEvent

        farm = FarmRepository.get_by_id(farm_id)
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        policies = CropInsurancePolicy.query.filter_by(farm_id=farm.id, status="active").all()
        extreme_events = MicroclimateThresholdEvent.query.filter(
            MicroclimateThresholdEvent.farm_id == farm.id,
            MicroclimateThresholdEvent.severity.in_(["critical", "high"]),
        ).all()

        results: list[dict] = []
        auto_filed_claims: list[dict] = []
        triggered_count = 0

        for pol in policies:
            base = CropInsuranceService.check_parametric_trigger(user, pol.id)
            window_extremes = [
                ev
                for ev in extreme_events
                if pol.start_date <= (ev.detected_at.date() if ev.detected_at else pol.start_date) <= pol.end_date
            ]
            trigger_met = bool(base["parametric_trigger_met"] or len(window_extremes) > 0)
            suggested_loss = float(base["recommended_claim_loss_pct"])
            if not trigger_met:
                suggested_loss = 0.0
            elif len(window_extremes) > 0:
                suggested_loss = round(max(suggested_loss, min(75.0, len(window_extremes) * 20.0)), 1)

            if trigger_met:
                triggered_count += 1

            existing_open = InsuranceClaim.query.filter(
                InsuranceClaim.policy_id == pol.id,
                InsuranceClaim.status.in_(["submitted", "under_review", "approved"]),
            ).first()

            filed_claim = None
            if auto_file_claims and trigger_met and existing_open is None:
                claim_amt = round(float(pol.sum_insured) * (max(15.0, suggested_loss) / 100.0), 2)
                loss_cause = "drought" if base["computed_rainfall_deficit_pct"] >= float(pol.threshold_rainfall_deficit_pct) else "heatwave"
                filed_claim = InsuranceClaim(
                    policy_id=pol.id,
                    farm_id=farm.id,
                    filed_by_id=user.id,
                    claim_number=f"CLM-{secrets.token_hex(4).upper()}",
                    loss_cause=loss_cause,
                    incident_date=utcnow().date(),
                    estimated_yield_loss_pct=max(15.0, suggested_loss),
                    claim_amount=claim_amt,
                    status="submitted",
                    assessment_notes="Auto-prepared by Phase 7C Parametric Weather & Microclimate Audit",
                )
                db.session.add(filed_claim)
                db.session.flush()
                auto_filed_claims.append(filed_claim.to_dict())

            results.append(
                {
                    **base,
                    "microclimate_extreme_events": len(window_extremes),
                    "parametric_trigger_met": trigger_met,
                    "recommended_claim_loss_pct": suggested_loss,
                    "auto_filed_claim_number": filed_claim.claim_number if filed_claim else None,
                }
            )

        AuditService.log(
            action="finance.insurance_parametric_audit",
            entity_type="farm",
            entity_id=farm.id,
            actor=user,
            details={
                "policies_scanned": len(policies),
                "triggered_count": triggered_count,
                "auto_filed_count": len(auto_filed_claims),
            },
        )
        db.session.commit()
        return {
            "farm_id": farm.id,
            "farm_name": farm.name,
            "policies_scanned": len(policies),
            "triggered_count": triggered_count,
            "microclimate_extreme_events_count": len(extreme_events),
            "auto_filed_claims": auto_filed_claims,
            "results": results,
        }
