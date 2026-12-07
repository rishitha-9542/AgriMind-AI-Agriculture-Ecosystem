"""Phase 3 PR 1: soil_tests table.

Revision ID: 20261207_0003
Revises: 20261207_0002
Create Date: 2026-12-07 20:20:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0003"
down_revision = "20261207_0002"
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
        "soil_tests",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("farm_id", BIGINT_PK, nullable=False),
        sa.Column("plot_id", BIGINT_PK, nullable=False),
        sa.Column("recorded_by_id", BIGINT_PK, nullable=True),
        sa.Column("sample_code", sa.String(length=50), nullable=False),
        sa.Column("sample_date", sa.Date(), nullable=False),
        sa.Column("sample_depth_cm", sa.Numeric(precision=6, scale=2), nullable=False, server_default="15.00"),
        sa.Column("testing_method", sa.String(length=50), nullable=False, server_default="lab"),
        sa.Column("nitrogen_kg_ha", sa.Numeric(precision=7, scale=2), nullable=False),
        sa.Column("phosphorus_kg_ha", sa.Numeric(precision=7, scale=2), nullable=False),
        sa.Column("potassium_kg_ha", sa.Numeric(precision=7, scale=2), nullable=False),
        sa.Column("ph", sa.Numeric(precision=4, scale=2), nullable=False),
        sa.Column("ec_ds_m", sa.Numeric(precision=6, scale=3), nullable=True),
        sa.Column("organic_carbon_pct", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("moisture_pct", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("calcium_ppm", sa.Numeric(precision=7, scale=2), nullable=True),
        sa.Column("magnesium_ppm", sa.Numeric(precision=7, scale=2), nullable=True),
        sa.Column("sulfur_ppm", sa.Numeric(precision=7, scale=2), nullable=True),
        sa.Column("zinc_ppm", sa.Numeric(precision=7, scale=2), nullable=True),
        sa.Column("iron_ppm", sa.Numeric(precision=7, scale=2), nullable=True),
        sa.Column("boron_ppm", sa.Numeric(precision=7, scale=2), nullable=True),
        sa.Column("soil_texture", sa.String(length=60), nullable=True),
        sa.Column("health_rating", sa.String(length=30), nullable=False, server_default="moderate"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_soil_tests_farm_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_soil_tests_plot_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], name="fk_soil_tests_recorded_by_id", ondelete="SET NULL"),
        sa.UniqueConstraint("sample_code", name="uq_soil_tests_sample_code"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_soil_tests_farm_id", "soil_tests", ["farm_id"])
    op.create_index("ix_soil_tests_plot_id", "soil_tests", ["plot_id"])
    op.create_index("ix_soil_tests_recorded_by_id", "soil_tests", ["recorded_by_id"])
    op.create_index("ix_soil_tests_sample_code", "soil_tests", ["sample_code"], unique=True)
    op.create_index("ix_soil_tests_sample_date", "soil_tests", ["sample_date"])
    op.create_index("ix_soil_tests_health_rating", "soil_tests", ["health_rating"])


def downgrade():
    op.drop_index("ix_soil_tests_health_rating", table_name="soil_tests")
    op.drop_index("ix_soil_tests_sample_date", table_name="soil_tests")
    op.drop_index("ix_soil_tests_sample_code", table_name="soil_tests")
    op.drop_index("ix_soil_tests_recorded_by_id", table_name="soil_tests")
    op.drop_index("ix_soil_tests_plot_id", table_name="soil_tests")
    op.drop_index("ix_soil_tests_farm_id", table_name="soil_tests")
    op.drop_table("soil_tests")
