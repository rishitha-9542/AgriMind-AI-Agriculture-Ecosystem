"""Phase 10 PR #137: Watershed structures and agroforestry tree stands.

Revision ID: 20261209_0079
Revises: 20261209_0078
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_0079"
down_revision = "20261209_0078"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "watershed_structures",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("created_by_id", sa.BigInteger(), nullable=False),
        sa.Column("structure_code", sa.String(length=40), nullable=False),
        sa.Column("structure_type", sa.String(length=40), nullable=False),
        sa.Column("capacity_m3", sa.Numeric(12, 2), nullable=False),
        sa.Column("current_storage_m3", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("catchment_area_ha", sa.Numeric(8, 2), nullable=False, server_default="2"),
        sa.Column("lined_geomembrane", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("structure_code", name="uq_watershed_structure_code"),
    )
    op.create_table(
        "agroforestry_tree_stands",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("recorded_by_id", sa.BigInteger(), nullable=False),
        sa.Column("species_name", sa.String(length=100), nullable=False),
        sa.Column("planting_pattern", sa.String(length=40), nullable=False, server_default="boundary_shelterbelt"),
        sa.Column("tree_count", sa.Integer(), nullable=False),
        sa.Column("age_years", sa.Numeric(5, 2), nullable=False, server_default="2"),
        sa.Column("survival_pct", sa.Numeric(5, 2), nullable=False, server_default="90"),
        sa.Column("annual_co2_sequestration_tonnes", sa.Numeric(10, 3), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("agroforestry_tree_stands")
    op.drop_table("watershed_structures")
