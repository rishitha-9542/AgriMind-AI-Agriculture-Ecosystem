"""Phase 6 enterprise data quality runs and SLA breach incidents.

Revision ID: 20261208_0044
Revises: 20261208_0043
Create Date: 2026-12-08 02:45:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0044"
down_revision = "20261208_0043"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "data_quality_check_runs",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("executed_by_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("scope", sa.String(length=40), nullable=False),
        sa.Column("overall_score_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("total_issues_found", sa.Integer(), nullable=False),
        sa.Column("critical_issues_count", sa.Integer(), nullable=False),
        sa.Column("checks_breakdown_json", sa.JSON(), nullable=False),
        sa.Column("executed_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["executed_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_data_quality_check_runs_executed_by_id", "data_quality_check_runs", ["executed_by_id"])
    op.create_index("ix_data_quality_check_runs_executed_at", "data_quality_check_runs", ["executed_at"])

    op.create_table(
        "sla_breach_incidents",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("opened_by_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("resolved_by_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("incident_code", sa.String(length=40), nullable=False),
        sa.Column("category", sa.String(length=50), nullable=False),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("entity_type", sa.String(length=60), nullable=False),
        sa.Column("entity_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("details_json", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("resolution_notes", sa.String(length=400), nullable=True),
        sa.Column("resolved_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["opened_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["resolved_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("incident_code", name="uq_sla_breach_incidents_code"),
    )
    op.create_index("ix_sla_breach_incidents_farm_id", "sla_breach_incidents", ["farm_id"])
    op.create_index("ix_sla_breach_incidents_opened_by_id", "sla_breach_incidents", ["opened_by_id"])
    op.create_index("ix_sla_breach_incidents_resolved_by_id", "sla_breach_incidents", ["resolved_by_id"])
    op.create_index("ix_sla_breach_incidents_incident_code", "sla_breach_incidents", ["incident_code"])
    op.create_index("ix_sla_breach_incidents_category", "sla_breach_incidents", ["category"])
    op.create_index("ix_sla_breach_incidents_severity", "sla_breach_incidents", ["severity"])
    op.create_index("ix_sla_breach_incidents_entity_type", "sla_breach_incidents", ["entity_type"])
    op.create_index("ix_sla_breach_incidents_status", "sla_breach_incidents", ["status"])


def downgrade():
    op.drop_index("ix_sla_breach_incidents_status", table_name="sla_breach_incidents")
    op.drop_index("ix_sla_breach_incidents_entity_type", table_name="sla_breach_incidents")
    op.drop_index("ix_sla_breach_incidents_severity", table_name="sla_breach_incidents")
    op.drop_index("ix_sla_breach_incidents_category", table_name="sla_breach_incidents")
    op.drop_index("ix_sla_breach_incidents_incident_code", table_name="sla_breach_incidents")
    op.drop_index("ix_sla_breach_incidents_resolved_by_id", table_name="sla_breach_incidents")
    op.drop_index("ix_sla_breach_incidents_opened_by_id", table_name="sla_breach_incidents")
    op.drop_index("ix_sla_breach_incidents_farm_id", table_name="sla_breach_incidents")
    op.drop_table("sla_breach_incidents")
    op.drop_index("ix_data_quality_check_runs_executed_at", table_name="data_quality_check_runs")
    op.drop_index("ix_data_quality_check_runs_executed_by_id", table_name="data_quality_check_runs")
    op.drop_table("data_quality_check_runs")
