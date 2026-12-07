"""Phase 2 AI tables: ml_models, crop_recommendations, and disease_detections.

Revision ID: 20261207_0002
Revises: 20261207_0001
Create Date: 2026-12-07 17:45:00

"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "20261207_0002"
down_revision = "20261207_0001"
branch_labels = None
depends_on = None

BIGINT_PK = sa.BigInteger().with_variant(sa.Integer(), "sqlite")
MYSQL_OPTS = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_unicode_ci",
}


def upgrade():
    op.create_table(
        "ml_models",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("task_type", sa.String(length=50), nullable=False),
        sa.Column("version", sa.String(length=40), nullable=False),
        sa.Column("algorithm", sa.String(length=100), nullable=False),
        sa.Column("dataset_name", sa.String(length=150), nullable=True),
        sa.Column("artifact_path", sa.String(length=500), nullable=False),
        sa.Column("metadata_path", sa.String(length=500), nullable=True),
        sa.Column("metrics_json", sa.JSON(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("trained_at", sa.DateTime(), nullable=True),
        sa.Column("created_by_id", BIGINT_PK, nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_ml_models_created_by_id", ondelete="SET NULL"),
        sa.UniqueConstraint("task_type", "version", name="uq_ml_models_task_version"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_ml_models_task_type", "ml_models", ["task_type"])
    op.create_index("ix_ml_models_is_active", "ml_models", ["is_active"])

    op.create_table(
        "crop_recommendations",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", BIGINT_PK, nullable=False),
        sa.Column("farm_id", BIGINT_PK, nullable=True),
        sa.Column("plot_id", BIGINT_PK, nullable=True),
        sa.Column("ml_model_id", BIGINT_PK, nullable=True),
        sa.Column("nitrogen", sa.Numeric(precision=7, scale=2), nullable=False),
        sa.Column("phosphorus", sa.Numeric(precision=7, scale=2), nullable=False),
        sa.Column("potassium", sa.Numeric(precision=7, scale=2), nullable=False),
        sa.Column("ph", sa.Numeric(precision=4, scale=2), nullable=False),
        sa.Column("temperature_c", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("humidity_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("rainfall_mm", sa.Numeric(precision=7, scale=2), nullable=False),
        sa.Column("recommended_crop", sa.String(length=100), nullable=False),
        sa.Column("confidence_score", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("top_candidates_json", sa.JSON(), nullable=False),
        sa.Column("soil_analysis_json", sa.JSON(), nullable=False),
        sa.Column("model_version", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_crop_rec_user_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_crop_rec_farm_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_crop_rec_plot_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["ml_model_id"], ["ml_models.id"], name="fk_crop_rec_ml_model_id", ondelete="SET NULL"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_crop_recommendations_user_id", "crop_recommendations", ["user_id"])
    op.create_index("ix_crop_recommendations_farm_id", "crop_recommendations", ["farm_id"])
    op.create_index("ix_crop_recommendations_plot_id", "crop_recommendations", ["plot_id"])
    op.create_index("ix_crop_recommendations_recommended_crop", "crop_recommendations", ["recommended_crop"])
    op.create_index("ix_crop_recommendations_created_at", "crop_recommendations", ["created_at"])

    op.create_table(
        "disease_detections",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", BIGINT_PK, nullable=False),
        sa.Column("farm_id", BIGINT_PK, nullable=True),
        sa.Column("plot_id", BIGINT_PK, nullable=True),
        sa.Column("ml_model_id", BIGINT_PK, nullable=True),
        sa.Column("image_path", sa.String(length=500), nullable=False),
        sa.Column("image_quality_json", sa.JSON(), nullable=False),
        sa.Column("crop_name", sa.String(length=100), nullable=True),
        sa.Column("predicted_disease", sa.String(length=150), nullable=False),
        sa.Column("confidence_score", sa.Numeric(precision=5, scale=4), nullable=False),
        sa.Column("top_predictions_json", sa.JSON(), nullable=False),
        sa.Column("severity_level", sa.String(length=30), nullable=False),
        sa.Column("affected_area_pct", sa.Numeric(precision=5, scale=2), nullable=False, server_default="0"),
        sa.Column("treatment_advice_json", sa.JSON(), nullable=False),
        sa.Column("model_version", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_disease_det_user_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_disease_det_farm_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_disease_det_plot_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["ml_model_id"], ["ml_models.id"], name="fk_disease_det_ml_model_id", ondelete="SET NULL"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_disease_detections_user_id", "disease_detections", ["user_id"])
    op.create_index("ix_disease_detections_farm_id", "disease_detections", ["farm_id"])
    op.create_index("ix_disease_detections_plot_id", "disease_detections", ["plot_id"])
    op.create_index("ix_disease_detections_predicted_disease", "disease_detections", ["predicted_disease"])
    op.create_index("ix_disease_detections_severity_level", "disease_detections", ["severity_level"])
    op.create_index("ix_disease_detections_created_at", "disease_detections", ["created_at"])


def downgrade():
    op.drop_index("ix_disease_detections_created_at", table_name="disease_detections")
    op.drop_index("ix_disease_detections_severity_level", table_name="disease_detections")
    op.drop_index("ix_disease_detections_predicted_disease", table_name="disease_detections")
    op.drop_index("ix_disease_detections_plot_id", table_name="disease_detections")
    op.drop_index("ix_disease_detections_farm_id", table_name="disease_detections")
    op.drop_index("ix_disease_detections_user_id", table_name="disease_detections")
    op.drop_table("disease_detections")

    op.drop_index("ix_crop_recommendations_created_at", table_name="crop_recommendations")
    op.drop_index("ix_crop_recommendations_recommended_crop", table_name="crop_recommendations")
    op.drop_index("ix_crop_recommendations_plot_id", table_name="crop_recommendations")
    op.drop_index("ix_crop_recommendations_farm_id", table_name="crop_recommendations")
    op.drop_index("ix_crop_recommendations_user_id", table_name="crop_recommendations")
    op.drop_table("crop_recommendations")

    op.drop_index("ix_ml_models_is_active", table_name="ml_models")
    op.drop_index("ix_ml_models_task_type", table_name="ml_models")
    op.drop_table("ml_models")
