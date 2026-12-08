"""Phase 7D PR #86: Signed automation webhook deliveries table.

Revision ID: 20261208_0067
Revises: 20261208_0066
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0067"
down_revision = "20261208_0066"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "automation_webhook_deliveries",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("rule_id", sa.BigInteger(), nullable=False),
        sa.Column("dispatched_by_id", sa.BigInteger(), nullable=False),
        sa.Column("delivery_uid", sa.String(length=40), nullable=False),
        sa.Column("target_url", sa.String(length=300), nullable=False),
        sa.Column("signature_header", sa.String(length=100), nullable=False),
        sa.Column("payload_sha256", sa.String(length=64), nullable=False),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="signed_queued"),
        sa.Column("dispatched_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["dispatched_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["rule_id"], ["automation_rules.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("delivery_uid", name="uq_automation_webhook_delivery_uid"),
    )
    op.create_index("ix_automation_webhook_deliveries_dispatched_at", "automation_webhook_deliveries", ["dispatched_at"])
    op.create_index("ix_automation_webhook_deliveries_rule_id", "automation_webhook_deliveries", ["rule_id"])


def downgrade() -> None:
    op.drop_index("ix_automation_webhook_deliveries_rule_id", table_name="automation_webhook_deliveries")
    op.drop_index("ix_automation_webhook_deliveries_dispatched_at", table_name="automation_webhook_deliveries")
    op.drop_table("automation_webhook_deliveries")
