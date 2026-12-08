"""Phase 6 agronomic calendar work orders and harvest readiness checks.

Revision ID: 20261208_0047
Revises: 20261208_0046
Create Date: 2026-12-08 03:30:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0047"
down_revision = "20261208_0046"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "field_tasks",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("plot_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("assigned_to_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("created_by_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("task_code", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("crop_name", sa.String(length=80), nullable=False),
        sa.Column("growth_stage", sa.String(length=60), nullable=True),
        sa.Column("task_type", sa.String(length=40), nullable=False),
        sa.Column("priority", sa.String(length=20), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("estimated_labor_hours", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("actual_labor_hours", sa.Numeric(precision=8, scale=2), nullable=True),
        sa.Column("crew_size", sa.Integer(), nullable=False),
        sa.Column("estimated_cost_inr", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("checklist_json", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["assigned_to_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("task_code", name="uq_field_tasks_code"),
    )
    op.create_index("ix_field_tasks_farm_id", "field_tasks", ["farm_id"])
    op.create_index("ix_field_tasks_plot_id", "field_tasks", ["plot_id"])
    op.create_index("ix_field_tasks_assigned_to_id", "field_tasks", ["assigned_to_id"])
    op.create_index("ix_field_tasks_created_by_id", "field_tasks", ["created_by_id"])
    op.create_index("ix_field_tasks_task_code", "field_tasks", ["task_code"])
    op.create_index("ix_field_tasks_crop_name", "field_tasks", ["crop_name"])
    op.create_index("ix_field_tasks_task_type", "field_tasks", ["task_type"])
    op.create_index("ix_field_tasks_priority", "field_tasks", ["priority"])
    op.create_index("ix_field_tasks_due_date", "field_tasks", ["due_date"])
    op.create_index("ix_field_tasks_status", "field_tasks", ["status"])

    op.create_table(
        "harvest_readiness_checks",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("plot_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("evaluated_by_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("crop_name", sa.String(length=80), nullable=False),
        sa.Column("sowing_date", sa.Date(), nullable=False),
        sa.Column("evaluation_date", sa.Date(), nullable=False),
        sa.Column("days_since_sowing", sa.Integer(), nullable=False),
        sa.Column("accumulated_gdd", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("target_gdd", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("soil_moisture_pct", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("forecast_rain_mm", sa.Numeric(precision=7, scale=2), nullable=False),
        sa.Column("readiness_score", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("readiness_status", sa.String(length=40), nullable=False),
        sa.Column("estimated_yield_kg", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("warehouse_capacity_ok", sa.Boolean(), nullable=False),
        sa.Column("recommended_action", sa.Text(), nullable=False),
        sa.Column("details_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["evaluated_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_harvest_readiness_checks_farm_id", "harvest_readiness_checks", ["farm_id"])
    op.create_index("ix_harvest_readiness_checks_plot_id", "harvest_readiness_checks", ["plot_id"])
    op.create_index("ix_harvest_readiness_checks_evaluated_by_id", "harvest_readiness_checks", ["evaluated_by_id"])
    op.create_index("ix_harvest_readiness_checks_evaluation_date", "harvest_readiness_checks", ["evaluation_date"])
    op.create_index("ix_harvest_readiness_checks_readiness_status", "harvest_readiness_checks", ["readiness_status"])


def downgrade():
    op.drop_index("ix_harvest_readiness_checks_readiness_status", table_name="harvest_readiness_checks")
    op.drop_index("ix_harvest_readiness_checks_evaluation_date", table_name="harvest_readiness_checks")
    op.drop_index("ix_harvest_readiness_checks_evaluated_by_id", table_name="harvest_readiness_checks")
    op.drop_index("ix_harvest_readiness_checks_plot_id", table_name="harvest_readiness_checks")
    op.drop_index("ix_harvest_readiness_checks_farm_id", table_name="harvest_readiness_checks")
    op.drop_table("harvest_readiness_checks")

    op.drop_index("ix_field_tasks_status", table_name="field_tasks")
    op.drop_index("ix_field_tasks_due_date", table_name="field_tasks")
    op.drop_index("ix_field_tasks_priority", table_name="field_tasks")
    op.drop_index("ix_field_tasks_task_type", table_name="field_tasks")
    op.drop_index("ix_field_tasks_crop_name", table_name="field_tasks")
    op.drop_index("ix_field_tasks_task_code", table_name="field_tasks")
    op.drop_index("ix_field_tasks_created_by_id", table_name="field_tasks")
    op.drop_index("ix_field_tasks_assigned_to_id", table_name="field_tasks")
    op.drop_index("ix_field_tasks_plot_id", table_name="field_tasks")
    op.drop_index("ix_field_tasks_farm_id", table_name="field_tasks")
    op.drop_table("field_tasks")
