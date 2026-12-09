"""Phase 9 PR #118: Biosecurity PHI rules, MRL residue tests & phytosanitary certificates.

Revision ID: 20261209_0074
Revises: 20261209_0073
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_0074"
down_revision = "20261209_0073"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "pre_harvest_interval_rules",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("plot_id", sa.BigInteger(), nullable=False),
        sa.Column("recorded_by_id", sa.BigInteger(), nullable=False),
        sa.Column("crop_name", sa.String(length=60), nullable=False),
        sa.Column("active_ingredient", sa.String(length=100), nullable=False),
        sa.Column("spray_date", sa.Date(), nullable=False),
        sa.Column("phi_days", sa.Integer(), nullable=False),
        sa.Column("safe_harvest_date", sa.Date(), nullable=False),
        sa.Column("codex_mrl_ppm", sa.Numeric(8, 4), nullable=False),
        sa.Column("eu_mrl_ppm", sa.Numeric(8, 4), nullable=False),
        sa.Column("lock_status", sa.String(length=30), nullable=False, server_default="locked"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "pesticide_mrl_tests",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("plot_id", sa.BigInteger(), nullable=False),
        sa.Column("submitted_by_id", sa.BigInteger(), nullable=False),
        sa.Column("sample_code", sa.String(length=50), nullable=False),
        sa.Column("laboratory_name", sa.String(length=140), nullable=False),
        sa.Column("target_market", sa.String(length=40), nullable=False, server_default="EU_EFSA"),
        sa.Column("analytes_json", sa.JSON(), nullable=False),
        sa.Column("max_ratio_to_limit", sa.Numeric(7, 4), nullable=False, server_default="0"),
        sa.Column("compliance_result", sa.String(length=30), nullable=False),
        sa.Column("tested_at", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["submitted_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("sample_code", name="uq_mrl_sample_code"),
    )
    op.create_table(
        "phytosanitary_certificates",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("mrl_test_id", sa.BigInteger(), nullable=False),
        sa.Column("issued_by_id", sa.BigInteger(), nullable=False),
        sa.Column("certificate_no", sa.String(length=50), nullable=False),
        sa.Column("commodity", sa.String(length=80), nullable=False),
        sa.Column("consignment_tonnes", sa.Numeric(10, 2), nullable=False),
        sa.Column("importing_country", sa.String(length=80), nullable=False),
        sa.Column("quarantine_pest_free", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("dossier_sha256", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="issued"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["issued_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["mrl_test_id"], ["pesticide_mrl_tests.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("certificate_no", name="uq_phyto_cert_no"),
    )
    op.create_table(
        "export_lot_inspections",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("certificate_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("inspector_id", sa.BigInteger(), nullable=False),
        sa.Column("container_seal_no", sa.String(length=50), nullable=False),
        sa.Column("moisture_pct", sa.Numeric(5, 2), nullable=False),
        sa.Column("foreign_matter_pct", sa.Numeric(5, 2), nullable=False, server_default="0"),
        sa.Column("ispm15_wood_compliant", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("verdict", sa.String(length=30), nullable=False, server_default="cleared"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["certificate_id"], ["phytosanitary_certificates.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["inspector_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("export_lot_inspections")
    op.drop_table("phytosanitary_certificates")
    op.drop_table("pesticide_mrl_tests")
    op.drop_table("pre_harvest_interval_rules")
