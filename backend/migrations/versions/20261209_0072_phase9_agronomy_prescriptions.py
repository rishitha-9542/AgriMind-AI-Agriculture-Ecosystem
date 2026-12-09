"""Phase 9 PR #114: Nutrient blend prescriptions, pest IPM alerts & seed certifications.

Revision ID: 20261209_0072
Revises: 20261209_0071
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_0072"
down_revision = "20261209_0071"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "nutrient_blend_prescriptions",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("plot_id", sa.BigInteger(), nullable=False),
        sa.Column("created_by_id", sa.BigInteger(), nullable=False),
        sa.Column("crop_name", sa.String(length=60), nullable=False),
        sa.Column("target_yield_t_ha", sa.Numeric(6, 2), nullable=False),
        sa.Column("area_ha", sa.Numeric(8, 3), nullable=False),
        sa.Column("total_product_kg", sa.Numeric(10, 2), nullable=False),
        sa.Column("estimated_cost_inr", sa.Numeric(12, 2), nullable=False),
        sa.Column("deficit_json", sa.JSON(), nullable=False),
        sa.Column("blend_json", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="prescribed"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "pest_ipm_alerts",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("plot_id", sa.BigInteger(), nullable=False),
        sa.Column("created_by_id", sa.BigInteger(), nullable=False),
        sa.Column("pest_key", sa.String(length=60), nullable=False),
        sa.Column("generation_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("cumulative_gdd", sa.Numeric(8, 2), nullable=False),
        sa.Column("current_stage", sa.String(length=50), nullable=False),
        sa.Column("action_urgency", sa.String(length=30), nullable=False),
        sa.Column("ipm_guidance", sa.Text(), nullable=False),
        sa.Column("acknowledged", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "seed_lot_certifications",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("certified_by_id", sa.BigInteger(), nullable=False),
        sa.Column("lot_code", sa.String(length=50), nullable=False),
        sa.Column("crop", sa.String(length=60), nullable=False),
        sa.Column("initial_germination_pct", sa.Numeric(5, 2), nullable=False),
        sa.Column("predicted_germination_pct", sa.Numeric(5, 2), nullable=False),
        sa.Column("moisture_pct", sa.Numeric(4, 2), nullable=False),
        sa.Column("storage_temp_c", sa.Numeric(5, 2), nullable=False),
        sa.Column("storage_days", sa.Integer(), nullable=False),
        sa.Column("remaining_certified_days", sa.Integer(), nullable=False),
        sa.Column("certified_viable", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("recommended_action", sa.String(length=40), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["certified_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("lot_code", name="uq_seed_cert_lot_code"),
    )


def downgrade() -> None:
    op.drop_table("seed_lot_certifications")
    op.drop_table("pest_ipm_alerts")
    op.drop_table("nutrient_blend_prescriptions")
