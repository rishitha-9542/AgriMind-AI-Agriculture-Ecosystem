"""Phase 9 PR #124: Farm workforce profiles, attendance muster & payroll runs.

Revision ID: 20261209_0077
Revises: 20261209_0076
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_0077"
down_revision = "20261209_0076"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "farm_worker_profiles",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("created_by_id", sa.BigInteger(), nullable=False),
        sa.Column("worker_code", sa.String(length=40), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("skill_category", sa.String(length=50), nullable=False, server_default="general_field"),
        sa.Column("daily_wage_inr", sa.Numeric(8, 2), nullable=False),
        sa.Column("piece_rate_per_kg_inr", sa.Numeric(7, 2), nullable=False, server_default="2.5"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("worker_code", name="uq_farm_worker_code"),
    )
    op.create_table(
        "workforce_attendance_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("worker_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("hours_worked", sa.Numeric(5, 2), nullable=False, server_default="8"),
        sa.Column("harvest_kg", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("earned_wage_inr", sa.Numeric(10, 2), nullable=False),
        sa.Column("task_label", sa.String(length=80), nullable=False, server_default="field_operations"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["worker_id"], ["farm_worker_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "workforce_payroll_runs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("approved_by_id", sa.BigInteger(), nullable=False),
        sa.Column("run_code", sa.String(length=40), nullable=False),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.Column("total_gross_inr", sa.Numeric(12, 2), nullable=False),
        sa.Column("worker_count", sa.Integer(), nullable=False),
        sa.Column("breakdown_json", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="disbursed"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["approved_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("run_code", name="uq_payroll_run_code"),
    )


def downgrade() -> None:
    op.drop_table("workforce_payroll_runs")
    op.drop_table("workforce_attendance_logs")
    op.drop_table("farm_worker_profiles")
