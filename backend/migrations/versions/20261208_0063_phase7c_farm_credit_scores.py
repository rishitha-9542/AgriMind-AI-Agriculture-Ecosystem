"""Phase 7C PR #79: Farm creditworthiness & bankability score reports table.

Revision ID: 20261208_0063
Revises: 20261208_0062
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0063"
down_revision = "20261208_0062"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "farm_credit_score_reports",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("computed_by_id", sa.BigInteger(), nullable=False),
        sa.Column("report_code", sa.String(length=40), nullable=False),
        sa.Column("credit_score", sa.Integer(), nullable=False),
        sa.Column("risk_grade", sa.String(length=16), nullable=False),
        sa.Column("recommended_credit_limit", sa.Float(), nullable=False),
        sa.Column("debt_service_coverage_ratio", sa.Float(), nullable=False),
        sa.Column("income_stability_score", sa.Float(), nullable=False),
        sa.Column("repayment_history_score", sa.Float(), nullable=False),
        sa.Column("contract_coverage_score", sa.Float(), nullable=False),
        sa.Column("insurance_protection_score", sa.Float(), nullable=False),
        sa.Column("factor_breakdown_json", sa.JSON(), nullable=False),
        sa.Column("scored_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["computed_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("report_code", name="uq_farm_credit_score_report_code"),
    )
    op.create_index("ix_farm_credit_score_reports_farm_id", "farm_credit_score_reports", ["farm_id"])
    op.create_index("ix_farm_credit_score_reports_scored_at", "farm_credit_score_reports", ["scored_at"])


def downgrade() -> None:
    op.drop_index("ix_farm_credit_score_reports_scored_at", table_name="farm_credit_score_reports")
    op.drop_index("ix_farm_credit_score_reports_farm_id", table_name="farm_credit_score_reports")
    op.drop_table("farm_credit_score_reports")
