"""Phase 10 PR #139: Soil microbiome assays, biofertilizer logs & compost curing batches.

Revision ID: 20261209_0081
Revises: 20261209_0080
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_0081"
down_revision = "20261209_0080"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "soil_microbiome_assays",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("plot_id", sa.BigInteger(), nullable=False),
        sa.Column("recorded_by_id", sa.BigInteger(), nullable=False),
        sa.Column("assay_code", sa.String(length=40), nullable=False),
        sa.Column("sample_date", sa.Date(), nullable=False),
        sa.Column("microbial_biomass_c_mg_kg", sa.Numeric(8, 2), nullable=False),
        sa.Column("soil_respiration_co2_ppm", sa.Numeric(8, 2), nullable=False),
        sa.Column("fungal_bacterial_ratio", sa.Numeric(5, 3), nullable=False),
        sa.Column("rhizobia_cfu_log10", sa.Numeric(5, 2), nullable=False, server_default="6.2"),
        sa.Column("mycorrhiza_colonization_pct", sa.Numeric(5, 2), nullable=False, server_default="35"),
        sa.Column("biological_health_score", sa.Numeric(5, 2), nullable=False),
        sa.Column("health_tier", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("assay_code", name="uq_microbiome_assay_code"),
    )
    op.create_table(
        "biofertilizer_inoculation_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("plot_id", sa.BigInteger(), nullable=False),
        sa.Column("applied_by_id", sa.BigInteger(), nullable=False),
        sa.Column("inoculant_strain", sa.String(length=80), nullable=False),
        sa.Column("carrier_medium", sa.String(length=40), nullable=False, server_default="liquid_consortium"),
        sa.Column("application_method", sa.String(length=40), nullable=False, server_default="seed_treatment"),
        sa.Column("dosage_ml_or_g_per_acre", sa.Numeric(8, 2), nullable=False),
        sa.Column("viable_cfu_per_ml", sa.String(length=30), nullable=False, server_default="1e9"),
        sa.Column("estimated_n_fixation_kg_ha", sa.Numeric(7, 2), nullable=False, server_default="25"),
        sa.Column("applied_date", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["applied_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "compost_batch_curings",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("managed_by_id", sa.BigInteger(), nullable=False),
        sa.Column("batch_code", sa.String(length=40), nullable=False),
        sa.Column("feedstock_blend", sa.String(length=140), nullable=False),
        sa.Column("tonnes_input", sa.Numeric(9, 2), nullable=False),
        sa.Column("initial_cn_ratio", sa.Numeric(5, 2), nullable=False, server_default="32"),
        sa.Column("current_cn_ratio", sa.Numeric(5, 2), nullable=False, server_default="28"),
        sa.Column("peak_core_temp_c", sa.Numeric(5, 2), nullable=False, server_default="58"),
        sa.Column("thermophilic_days", sa.Integer(), nullable=False, server_default="4"),
        sa.Column("moisture_pct", sa.Numeric(5, 2), nullable=False, server_default="45"),
        sa.Column("maturity_status", sa.String(length=30), nullable=False, server_default="curing"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["managed_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("batch_code", name="uq_compost_curing_code"),
    )


def downgrade() -> None:
    op.drop_table("compost_batch_curings")
    op.drop_table("biofertilizer_inoculation_logs")
    op.drop_table("soil_microbiome_assays")
