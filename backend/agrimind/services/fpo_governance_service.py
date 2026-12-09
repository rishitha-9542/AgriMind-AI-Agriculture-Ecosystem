"""Phase 8 FPO Cooperative Governance, Share Equity & Patronage Dividend Service."""

from __future__ import annotations

import uuid

from agrimind.common.errors import ApiError
from agrimind.extensions import db
from agrimind.models.fpo_governance import FpoDividendRun, FpoMemberShare, FpoOrganization, FpoResolutionVote
from agrimind.models.user import User
from agrimind.repositories.farm_repository import FarmRepository
from agrimind.services.audit_service import AuditService
from agrimind.services.farm_service import FarmService


class FpoGovernanceService:
    @staticmethod
    def list_fpos() -> list[dict]:
        return [f.to_dict() for f in FpoOrganization.query.order_by(FpoOrganization.id.desc()).all()]

    @staticmethod
    def create_fpo(user: User, payload: dict) -> dict:
        reg = (payload.get("registration_number") or f"FPO-{uuid.uuid4().hex[:6].upper()}").strip().upper()
        if FpoOrganization.query.filter_by(registration_number=reg).first():
            raise ApiError("Registration number already exists.", status_code=409, code="DUPLICATE_FPO")
        fpo = FpoOrganization(
            created_by_id=user.id,
            registration_number=reg,
            name=payload["name"].strip(),
            district=payload["district"].strip(),
            state=payload["state"].strip(),
            authorized_capital_inr=float(payload.get("authorized_capital_inr", 1000000.0)),
            share_face_value_inr=float(payload.get("share_face_value_inr", 100.0)),
            quorum_pct=float(payload.get("quorum_pct", 51.0)),
        )
        db.session.add(fpo)
        db.session.flush()
        AuditService.log("fpo.created", "fpo_organization", fpo.id, actor=user, details={"name": fpo.name, "reg": reg})
        db.session.commit()
        return fpo.to_dict()

    @staticmethod
    def allot_member_shares(user: User, fpo_id: int, payload: dict) -> dict:
        fpo = db.session.get(FpoOrganization, fpo_id)
        if not fpo:
            raise ApiError("FPO organization not found.", status_code=404, code="FPO_NOT_FOUND")
        farm = FarmRepository.get_by_id(payload["farm_id"])
        if not farm:
            raise ApiError("Farm not found.", status_code=404, code="FARM_NOT_FOUND")
        FarmService._ensure_farm_write_access(user, farm)

        shares = int(payload["shares_held"])
        if shares < 1:
            raise ApiError("shares_held must be >= 1.", status_code=400, code="INVALID_SHARES")
        paid_up = round(shares * float(fpo.share_face_value_inr), 2)
        cert = FpoMemberShare(
            fpo_id=fpo.id,
            farm_id=farm.id,
            member_user_id=farm.owner_id,
            certificate_no=f"CERT-{uuid.uuid4().hex[:8].upper()}",
            shares_held=shares,
            paid_up_capital_inr=paid_up,
            patronage_volume_quintals=float(payload.get("patronage_volume_quintals", 0.0)),
            member_role=payload.get("member_role", "member"),
        )
        db.session.add(cert)
        db.session.flush()
        AuditService.log("fpo.shares_allotted", "fpo_member_share", cert.id, actor=user, details={"fpo_id": fpo.id, "shares": shares})
        db.session.commit()
        return cert.to_dict()

    @staticmethod
    def list_members(fpo_id: int) -> list[dict]:
        return [m.to_dict() for m in FpoMemberShare.query.filter_by(fpo_id=fpo_id).all()]

    @staticmethod
    def declare_dividend_run(user: User, fpo_id: int, payload: dict) -> dict:
        fpo = db.session.get(FpoOrganization, fpo_id)
        if not fpo:
            raise ApiError("FPO organization not found.", status_code=404, code="FPO_NOT_FOUND")
        members = FpoMemberShare.query.filter_by(fpo_id=fpo.id).all()
        if not members:
            raise ApiError("Cannot declare dividend for an FPO with zero members.", status_code=400, code="NO_FPO_MEMBERS")

        surplus = float(payload["surplus_pool_inr"])
        eq_wt = float(payload.get("equity_weight_pct", 40.0))
        pat_wt = float(payload.get("patronage_weight_pct", 60.0))
        if abs((eq_wt + pat_wt) - 100.0) > 0.01:
            raise ApiError("equity_weight_pct + patronage_weight_pct must equal 100.", status_code=400, code="INVALID_WEIGHTS")

        total_shares = sum(m.shares_held for m in members) or 1
        total_pat = sum(float(m.patronage_volume_quintals) for m in members)
        eq_pool = surplus * (eq_wt / 100.0)
        pat_pool = surplus * (pat_wt / 100.0)

        allocations = []
        for m in members:
            eq_payout = eq_pool * (m.shares_held / total_shares)
            pat_payout = (pat_pool * (float(m.patronage_volume_quintals) / total_pat)) if total_pat > 0 else (pat_pool * (m.shares_held / total_shares))
            allocations.append({
                "certificate_no": m.certificate_no,
                "farm_id": m.farm_id,
                "shares_held": m.shares_held,
                "patronage_quintals": float(m.patronage_volume_quintals),
                "equity_dividend_inr": round(eq_payout, 2),
                "patronage_bonus_inr": round(pat_payout, 2),
                "total_payout_inr": round(eq_payout + pat_payout, 2),
            })

        run = FpoDividendRun(
            fpo_id=fpo.id,
            declared_by_id=user.id,
            fiscal_year=payload.get("fiscal_year", "FY2026-27"),
            surplus_pool_inr=surplus,
            equity_weight_pct=eq_wt,
            patronage_weight_pct=pat_wt,
            allocations_json=allocations,
        )
        db.session.add(run)
        db.session.flush()
        AuditService.log("fpo.dividend_declared", "fpo_dividend_run", run.id, actor=user, details={"surplus_pool_inr": surplus})
        db.session.commit()
        return run.to_dict()

    @staticmethod
    def list_dividends(fpo_id: int) -> list[dict]:
        return [d.to_dict() for d in FpoDividendRun.query.filter_by(fpo_id=fpo_id).order_by(FpoDividendRun.id.desc()).all()]

    @staticmethod
    def create_resolution(user: User, fpo_id: int, payload: dict) -> dict:
        fpo = db.session.get(FpoOrganization, fpo_id)
        if not fpo:
            raise ApiError("FPO organization not found.", status_code=404, code="FPO_NOT_FOUND")
        res = FpoResolutionVote(
            fpo_id=fpo.id,
            proposed_by_id=user.id,
            title=payload["title"].strip(),
            resolution_type=payload.get("resolution_type", "agm_ordinary"),
        )
        db.session.add(res)
        db.session.commit()
        return res.to_dict()

    @staticmethod
    def cast_vote(user: User, res_id: int, choice: str) -> dict:
        res = db.session.get(FpoResolutionVote, res_id)
        if not res:
            raise ApiError("Resolution not found.", status_code=404, code="RESOLUTION_NOT_FOUND")
        if res.status != "open":
            raise ApiError("Voting is closed on this resolution.", status_code=400, code="VOTING_CLOSED")
        voters = list(res.voter_ids_json or [])
        if user.id in voters:
            raise ApiError("You have already voted on this resolution.", status_code=409, code="DUPLICATE_VOTE")
        if choice == "for":
            res.votes_for += 1
        elif choice == "against":
            res.votes_against += 1
        elif choice == "abstain":
            res.votes_abstain += 1
        else:
            raise ApiError("Vote choice must be 'for', 'against', or 'abstain'.", status_code=400, code="INVALID_VOTE")
        voters.append(user.id)
        res.voter_ids_json = voters
        db.session.commit()
        return res.to_dict()

    @staticmethod
    def list_resolutions(fpo_id: int) -> list[dict]:
        return [r.to_dict() for r in FpoResolutionVote.query.filter_by(fpo_id=fpo_id).order_by(FpoResolutionVote.id.desc()).all()]
