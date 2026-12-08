"""Phase 7A PR #61: AI recommendation & disease detection feedback loop table.

Revision ID: 20261208_0051
Revises: 20261208_0050
Create Date: 2026-12-08
"""

from alembic import op
import sqlalchemy as sa


revision = "20261208_0051"
down_revision = "20261208_0050"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ai_recommendation_feedbacks",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("recommendation_id", sa.BigInteger(), nullable=True),
        sa.Column("detection_id", sa.BigInteger(), nullable=True),
        sa.Column("feedback_target", sa.String(length=40), nullable=False),
        sa.Column("rating_1_to_5", sa.SmallInteger(), nullable=False),
        sa.Column("adoption_status", sa.String(length=30), nullable=False, server_default="adopted"),
        sa.Column("actual_crop_grown", sa.String(length=80), nullable=True),
        sa.Column("actual_yield_kg_acre", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("outcome_notes", sa.String(length=400), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recommendation_id"], ["crop_recommendations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["detection_id"], ["disease_detections.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ai_recommendation_feedbacks_user_id", "ai_recommendation_feedbacks", ["user_id"])
    op.create_index(
        "ix_ai_recommendation_feedbacks_recommendation_id", "ai_recommendation_feedbacks", ["recommendation_id"]
    )
    op.create_index("ix_ai_recommendation_feedbacks_detection_id", "ai_recommendation_feedbacks", ["detection_id"])
    op.create_index(
        "ix_ai_recommendation_feedbacks_feedback_target", "ai_recommendation_feedbacks", ["feedback_target"]
    )
    op.create_index(
        "ix_ai_recommendation_feedbacks_adoption_status", "ai_recommendation_feedbacks", ["adoption_status"]
    )


def downgrade() -> None:
    op.drop_index("ix_ai_recommendation_feedbacks_adoption_status", table_name="ai_recommendation_feedbacks")
    op.drop_index("ix_ai_recommendation_feedbacks_feedback_target", table_name="ai_recommendation_feedbacks")
    op.drop_index("ix_ai_recommendation_feedbacks_detection_id", table_name="ai_recommendation_feedbacks")
    op.drop_index("ix_ai_recommendation_feedbacks_recommendation_id", table_name="ai_recommendation_feedbacks")
    op.drop_index("ix_ai_recommendation_feedbacks_user_id", table_name="ai_recommendation_feedbacks")
    op.drop_table("ai_recommendation_feedbacks")
