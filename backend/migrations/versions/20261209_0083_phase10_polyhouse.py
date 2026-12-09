"""Phase 10 PR #141: Polyhouse bays and hydroponic nutrient doses.

Revision ID: 20261209_0083
Revises: 20261209_0082
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_0083"
down_revision = "20261209_0082"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "polyhouse_bays",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("created_by_id", sa.BigInteger(), nullable=False),
        sa.Column("bay_code", sa.String(length=40), nullable=False),
        sa.Column("structure_type", sa.String(length=40), nullable=False, server_default="naturally_ventilated_polyhouse"),
        sa.Column("area_sqm", sa.Numeric(10, 2), nullable=False),
        sa.Column("active_crop", sa.String(length=80), nullable=False),
        sa.Column("growing_medium", sa.String(length=40), nullable=False, server_default="cocopeat_slab"),
        sa.Column("target_ec_ds_m", sa.Numeric(4, 2), nullable=False, server_default="2.2"),
        sa.Column("target_ph", sa.Numeric(4, 2), nullable=False, server_default="5.9"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("bay_code", name="uq_polyhouse_bay_code"),
    )
    op.create_table(
        "hydroponic_nutrient_doses",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("bay_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("measured_ec_ds_m", sa.Numeric(4, 2), nullable=False),
        sa.Column("measured_ph", sa.Numeric(4, 2), nullable=False),
        sa.Column("inside_temp_c", sa.Numeric(5, 2), nullable=False),
        sa.Column("inside_rh_pct", sa.Numeric(5, 2), nullable=False),
        sa.Column("vpd_kpa", sa.Numeric(5, 3), nullable=False),
        sa.Column("stock_a_b_dose_ml", sa.Numeric(8, 2), nullable=False),
        sa.Column("acid_base_adjust_ml", sa.Numeric(8, 2), nullable=False),
        sa.Column("actuator_commands_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["bay_id"], ["polyhouse_bays.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("hydroponic_nutrient_doses")
    op.drop_table("polyhouse_bays")
