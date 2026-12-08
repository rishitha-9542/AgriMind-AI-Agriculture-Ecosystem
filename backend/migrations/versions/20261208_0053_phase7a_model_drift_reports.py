"""Phase 7A PR #63: Model feature & confidence drift evaluation reports table.

Revision ID: 20261208_0053
Revises: 20261208_0052
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0053"
down_revision = "20261208_0052"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "model_drift_reports",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("ml_model_id", sa.BigInteger(), nullable=False),
        sa.Column("evaluated_by_id", sa.BigInteger(), nullable=True),
        sa.Column("task_type", sa.String(length=50), nullable=False),
        sa.Column("sample_size", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("overall_psi", sa.Numeric(precision=6, scale=4), nullable=False, server_default="0.0000"),
        sa.Column("avg_confidence", sa.Numeric(precision=5, scale=4), nullable=False, server_default="0.0000"),
        sa.Column("drift_status", sa.String(length=30), nullable=False, server_default="stable"),
        sa.Column("retraining_recommended", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("report_details_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["ml_model_id"], ["ml_models.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["evaluated_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_model_drift_reports_ml_model_id", "model_drift_reports", ["ml_model_id"])
    op.create_index("ix_model_drift_reports_task_type", "model_drift_reports", ["task_type"])
    op.create_index("ix_model_drift_reports_drift_status", "model_drift_reports", ["drift_status"])


def downgrade() -> None:
    op.drop_index("ix_model_drift_reports_drift_status", table_name="model_drift_reports")
    op.drop_index("ix_model_drift_reports_task_type", table_name="model_drift_reports")
    op.drop_index("ix_model_drift_reports_ml_model_id", table_name="model_drift_reports")
    op.drop_table("model_drift_reports")
