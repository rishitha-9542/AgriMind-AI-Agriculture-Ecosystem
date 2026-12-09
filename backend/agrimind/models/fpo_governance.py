"""Phase 8 Farmer Producer Organization (FPO) Governance, Equity & Dividends ORM models."""

from agrimind.extensions import db
from agrimind.models.base import BIGINT_PK, TimestampMixin


class FpoOrganization(TimestampMixin, db.Model):
    """Registered Farmer Producer Company / Cooperative society."""

    __tablename__ = "fpo_organizations"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    created_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    registration_number = db.Column(db.String(60), unique=True, nullable=False, index=True)
    name = db.Column(db.String(160), nullable=False)
    district = db.Column(db.String(80), nullable=False)
    state = db.Column(db.String(80), nullable=False)
    authorized_capital_inr = db.Column(db.Numeric(14, 2), nullable=False, default=1000000.0)
    share_face_value_inr = db.Column(db.Numeric(10, 2), nullable=False, default=100.0)
    quorum_pct = db.Column(db.Numeric(5, 2), nullable=False, default=51.0)
    status = db.Column(db.String(30), nullable=False, default="active", index=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "registration_number": self.registration_number,
            "name": self.name,
            "district": self.district,
            "state": self.state,
            "authorized_capital_inr": float(self.authorized_capital_inr),
            "share_face_value_inr": float(self.share_face_value_inr),
            "quorum_pct": float(self.quorum_pct),
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class FpoMemberShare(TimestampMixin, db.Model):
    """Farmer member equity share certificate & patronage contribution ledger."""

    __tablename__ = "fpo_member_shares"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    fpo_id = db.Column(BIGINT_PK, db.ForeignKey("fpo_organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_id = db.Column(BIGINT_PK, db.ForeignKey("farms.id", ondelete="CASCADE"), nullable=False, index=True)
    member_user_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    certificate_no = db.Column(db.String(50), unique=True, nullable=False, index=True)
    shares_held = db.Column(db.Integer, nullable=False)
    paid_up_capital_inr = db.Column(db.Numeric(12, 2), nullable=False)
    patronage_volume_quintals = db.Column(db.Numeric(12, 2), nullable=False, default=0.0)
    member_role = db.Column(db.String(40), nullable=False, default="member")

    fpo = db.relationship("FpoOrganization", foreign_keys=[fpo_id])
    farm = db.relationship("Farm", foreign_keys=[farm_id])

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "fpo_id": self.fpo_id,
            "fpo_name": self.fpo.name if self.fpo else None,
            "farm_id": self.farm_id,
            "farm_name": self.farm.name if self.farm else None,
            "member_user_id": self.member_user_id,
            "certificate_no": self.certificate_no,
            "shares_held": self.shares_held,
            "paid_up_capital_inr": float(self.paid_up_capital_inr),
            "patronage_volume_quintals": float(self.patronage_volume_quintals),
            "member_role": self.member_role,
        }


class FpoDividendRun(TimestampMixin, db.Model):
    """Fiscal year patronage & equity dividend distribution run."""

    __tablename__ = "fpo_dividend_runs"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    fpo_id = db.Column(BIGINT_PK, db.ForeignKey("fpo_organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    declared_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    fiscal_year = db.Column(db.String(20), nullable=False)
    surplus_pool_inr = db.Column(db.Numeric(14, 2), nullable=False)
    equity_weight_pct = db.Column(db.Numeric(5, 2), nullable=False, default=40.0)
    patronage_weight_pct = db.Column(db.Numeric(5, 2), nullable=False, default=60.0)
    allocations_json = db.Column(db.JSON, nullable=False, default=list)
    status = db.Column(db.String(30), nullable=False, default="declared")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "fpo_id": self.fpo_id,
            "fiscal_year": self.fiscal_year,
            "surplus_pool_inr": float(self.surplus_pool_inr),
            "equity_weight_pct": float(self.equity_weight_pct),
            "patronage_weight_pct": float(self.patronage_weight_pct),
            "allocations": self.allocations_json or [],
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class FpoResolutionVote(TimestampMixin, db.Model):
    """Board & Annual General Meeting (AGM) resolution voting record."""

    __tablename__ = "fpo_resolution_votes"

    id = db.Column(BIGINT_PK, primary_key=True, autoincrement=True)
    fpo_id = db.Column(BIGINT_PK, db.ForeignKey("fpo_organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    proposed_by_id = db.Column(BIGINT_PK, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    title = db.Column(db.String(180), nullable=False)
    resolution_type = db.Column(db.String(40), nullable=False, default="agm_ordinary")
    votes_for = db.Column(db.Integer, nullable=False, default=0)
    votes_against = db.Column(db.Integer, nullable=False, default=0)
    votes_abstain = db.Column(db.Integer, nullable=False, default=0)
    voter_ids_json = db.Column(db.JSON, nullable=False, default=list)
    status = db.Column(db.String(30), nullable=False, default="open", index=True)

    def to_dict(self) -> dict:
        total = self.votes_for + self.votes_against + self.votes_abstain
        return {
            "id": self.id,
            "fpo_id": self.fpo_id,
            "title": self.title,
            "resolution_type": self.resolution_type,
            "votes_for": self.votes_for,
            "votes_against": self.votes_against,
            "votes_abstain": self.votes_abstain,
            "total_votes_cast": total,
            "approval_pct": round((self.votes_for / max(1, self.votes_for + self.votes_against)) * 100.0, 2),
            "status": self.status,
        }
