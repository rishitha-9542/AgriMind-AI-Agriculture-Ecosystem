"""Phase 8 PR #110: FPO governance, member shares, dividend runs & AGM votes.

Revision ID: 20261209_0070
Revises: 20261209_0069
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_0070"
down_revision = "20261209_0069"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "fpo_organizations",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("created_by_id", sa.BigInteger(), nullable=False),
        sa.Column("registration_number", sa.String(length=60), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("district", sa.String(length=80), nullable=False),
        sa.Column("state", sa.String(length=80), nullable=False),
        sa.Column("authorized_capital_inr", sa.Numeric(14, 2), nullable=False, server_default="1000000"),
        sa.Column("share_face_value_inr", sa.Numeric(10, 2), nullable=False, server_default="100"),
        sa.Column("quorum_pct", sa.Numeric(5, 2), nullable=False, server_default="51"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("registration_number", name="uq_fpo_reg_number"),
    )

    op.create_table(
        "fpo_member_shares",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("fpo_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("member_user_id", sa.BigInteger(), nullable=False),
        sa.Column("certificate_no", sa.String(length=50), nullable=False),
        sa.Column("shares_held", sa.Integer(), nullable=False),
        sa.Column("paid_up_capital_inr", sa.Numeric(12, 2), nullable=False),
        sa.Column("patronage_volume_quintals", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("member_role", sa.String(length=40), nullable=False, server_default="member"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["fpo_id"], ["fpo_organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["member_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("certificate_no", name="uq_fpo_share_cert"),
    )
    op.create_index("ix_fpo_member_shares_fpo_id", "fpo_member_shares", ["fpo_id"])

    op.create_table(
        "fpo_dividend_runs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("fpo_id", sa.BigInteger(), nullable=False),
        sa.Column("declared_by_id", sa.BigInteger(), nullable=False),
        sa.Column("fiscal_year", sa.String(length=20), nullable=False),
        sa.Column("surplus_pool_inr", sa.Numeric(14, 2), nullable=False),
        sa.Column("equity_weight_pct", sa.Numeric(5, 2), nullable=False, server_default="40"),
        sa.Column("patronage_weight_pct", sa.Numeric(5, 2), nullable=False, server_default="60"),
        sa.Column("allocations_json", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="declared"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["declared_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["fpo_id"], ["fpo_organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "fpo_resolution_votes",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("fpo_id", sa.BigInteger(), nullable=False),
        sa.Column("proposed_by_id", sa.BigInteger(), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("resolution_type", sa.String(length=40), nullable=False, server_default="agm_ordinary"),
        sa.Column("votes_for", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("votes_against", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("votes_abstain", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("voter_ids_json", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="open"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["fpo_id"], ["fpo_organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["proposed_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("fpo_resolution_votes")
    op.drop_table("fpo_dividend_runs")
    op.drop_index("ix_fpo_member_shares_fpo_id", table_name="fpo_member_shares")
    op.drop_table("fpo_member_shares")
    op.drop_table("fpo_organizations")
