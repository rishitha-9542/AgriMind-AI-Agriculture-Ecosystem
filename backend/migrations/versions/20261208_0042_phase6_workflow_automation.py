"""Phase 6 workflow automation engine tables (automation_rules, automation_execution_logs).

Revision ID: 20261208_0042
Revises: 20261208_0041
Create Date: 2026-12-08 02:15:00
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0042"
down_revision = "20261208_0041"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "automation_rules",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("farm_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("trigger_type", sa.String(length=50), nullable=False),
        sa.Column("condition_json", sa.JSON(), nullable=False),
        sa.Column("action_type", sa.String(length=50), nullable=False),
        sa.Column("action_params_json", sa.JSON(), nullable=False),
        sa.Column("cooldown_minutes", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("last_triggered_at", sa.DateTime(), nullable=True),
        sa.Column("trigger_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_automation_rules_user_id", "automation_rules", ["user_id"])
    op.create_index("ix_automation_rules_farm_id", "automation_rules", ["farm_id"])
    op.create_index("ix_automation_rules_trigger_type", "automation_rules", ["trigger_type"])
    op.create_index("ix_automation_rules_action_type", "automation_rules", ["action_type"])
    op.create_index("ix_automation_rules_is_active", "automation_rules", ["is_active"])

    op.create_table(
        "automation_execution_logs",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("rule_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("farm_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=True),
        sa.Column("executed_by_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("trigger_type", sa.String(length=50), nullable=False),
        sa.Column("action_type", sa.String(length=50), nullable=False),
        sa.Column("dry_run", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("matched_count", sa.Integer(), nullable=False),
        sa.Column("result_summary", sa.String(length=400), nullable=False),
        sa.Column("action_artifact_json", sa.JSON(), nullable=True),
        sa.Column("executed_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["executed_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["rule_id"], ["automation_rules.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_automation_execution_logs_rule_id", "automation_execution_logs", ["rule_id"])
    op.create_index("ix_automation_execution_logs_farm_id", "automation_execution_logs", ["farm_id"])
    op.create_index("ix_automation_execution_logs_executed_by_id", "automation_execution_logs", ["executed_by_id"])
    op.create_index("ix_automation_execution_logs_status", "automation_execution_logs", ["status"])
    op.create_index("ix_automation_execution_logs_executed_at", "automation_execution_logs", ["executed_at"])


def downgrade():
    op.drop_index("ix_automation_execution_logs_executed_at", table_name="automation_execution_logs")
    op.drop_index("ix_automation_execution_logs_status", table_name="automation_execution_logs")
    op.drop_index("ix_automation_execution_logs_executed_by_id", table_name="automation_execution_logs")
    op.drop_index("ix_automation_execution_logs_farm_id", table_name="automation_execution_logs")
    op.drop_index("ix_automation_execution_logs_rule_id", table_name="automation_execution_logs")
    op.drop_table("automation_execution_logs")

    op.drop_index("ix_automation_rules_is_active", table_name="automation_rules")
    op.drop_index("ix_automation_rules_action_type", table_name="automation_rules")
    op.drop_index("ix_automation_rules_trigger_type", table_name="automation_rules")
    op.drop_index("ix_automation_rules_farm_id", table_name="automation_rules")
    op.drop_index("ix_automation_rules_user_id", table_name="automation_rules")
    op.drop_table("automation_rules")
