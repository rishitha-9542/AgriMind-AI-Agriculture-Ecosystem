"""Phase 6 enterprise reporting definitions, snapshots, and tenant quotas.

Revision ID: 20261208_0043
Revises: 20261208_0042
Create Date: 2026-12-08 02:30:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0043"
down_revision = "20261208_0042"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "report_definitions",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("created_by_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("report_code", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("report_domain", sa.String(length=50), nullable=False),
        sa.Column("cadence", sa.String(length=20), nullable=False),
        sa.Column("output_format", sa.String(length=15), nullable=False),
        sa.Column("filter_config_json", sa.JSON(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("last_run_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("report_code", name="uq_report_definitions_code"),
    )
    op.create_index("ix_report_definitions_created_by_id", "report_definitions", ["created_by_id"])
    op.create_index("ix_report_definitions_report_code", "report_definitions", ["report_code"])
    op.create_index("ix_report_definitions_report_domain", "report_definitions", ["report_domain"])
    op.create_index("ix_report_definitions_is_active", "report_definitions", ["is_active"])

    op.create_table(
        "generated_report_runs",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("definition_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("triggered_by_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("report_domain", sa.String(length=50), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("row_count", sa.Integer(), nullable=False),
        sa.Column("summary_metrics_json", sa.JSON(), nullable=False),
        sa.Column("snapshot_rows_json", sa.JSON(), nullable=False),
        sa.Column("generated_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["definition_id"], ["report_definitions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["triggered_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_generated_report_runs_definition_id", "generated_report_runs", ["definition_id"])
    op.create_index("ix_generated_report_runs_triggered_by_id", "generated_report_runs", ["triggered_by_id"])
    op.create_index("ix_generated_report_runs_report_domain", "generated_report_runs", ["report_domain"])
    op.create_index("ix_generated_report_runs_generated_at", "generated_report_runs", ["generated_at"])

    op.create_table(
        "organization_quotas",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("updated_by_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("tier_name", sa.String(length=60), nullable=False),
        sa.Column("max_farms", sa.Integer(), nullable=False),
        sa.Column("max_plots", sa.Integer(), nullable=False),
        sa.Column("max_iot_devices", sa.Integer(), nullable=False),
        sa.Column("max_users", sa.Integer(), nullable=False),
        sa.Column("api_rate_limit_rpm", sa.Integer(), nullable=False),
        sa.Column("retention_days", sa.Integer(), nullable=False),
        sa.Column("notes", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["updated_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade():
    op.drop_table("organization_quotas")
    op.drop_index("ix_generated_report_runs_generated_at", table_name="generated_report_runs")
    op.drop_index("ix_generated_report_runs_report_domain", table_name="generated_report_runs")
    op.drop_index("ix_generated_report_runs_triggered_by_id", table_name="generated_report_runs")
    op.drop_index("ix_generated_report_runs_definition_id", table_name="generated_report_runs")
    op.drop_table("generated_report_runs")
    op.drop_index("ix_report_definitions_is_active", table_name="report_definitions")
    op.drop_index("ix_report_definitions_report_domain", table_name="report_definitions")
    op.drop_index("ix_report_definitions_report_code", table_name="report_definitions")
    op.drop_index("ix_report_definitions_created_by_id", table_name="report_definitions")
    op.drop_table("report_definitions")
