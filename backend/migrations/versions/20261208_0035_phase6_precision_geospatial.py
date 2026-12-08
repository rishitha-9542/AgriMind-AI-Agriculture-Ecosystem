"""Phase 6 Precision Agriculture Plot GeoZones & Variable-Rate Prescriptions migration."""

import sqlalchemy as sa
from alembic import op

revision = "20261208_0035"
down_revision = "20261208_0034"
branch_labels = None
depends_on = None


def _table_kwargs():
    bind = op.get_bind()
    if bind.dialect.name == "mysql":
        return {"mysql_engine": "InnoDB", "mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"}
    return {}


def upgrade():
    pk_type = sa.BigInteger().with_variant(sa.Integer(), "sqlite")

    op.create_table(
        "plot_geo_zones",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("plot_id", pk_type, nullable=False),
        sa.Column("created_by_id", pk_type, nullable=False),
        sa.Column("zone_code", sa.String(40), nullable=False),
        sa.Column("zone_name", sa.String(120), nullable=False),
        sa.Column("zone_class", sa.String(30), nullable=False, server_default="moderate_vigor"),
        sa.Column("area_acres", sa.Numeric(8, 3), nullable=False),
        sa.Column("centroid_lat", sa.Numeric(9, 6), nullable=True),
        sa.Column("centroid_lng", sa.Numeric(9, 6), nullable=True),
        sa.Column("geojson_polygon_json", sa.JSON(), nullable=False),
        sa.Column("ndvi_score", sa.Numeric(5, 3), nullable=False, server_default="0.550"),
        sa.Column("ndwi_score", sa.Numeric(5, 3), nullable=False, server_default="0.150"),
        sa.Column("moisture_index", sa.Numeric(5, 2), nullable=False, server_default="45.00"),
        sa.Column("slope_pct", sa.Numeric(5, 2), nullable=False, server_default="1.50"),
        sa.Column("notes", sa.String(300), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_plot_geo_zones"),
        sa.UniqueConstraint("plot_id", "zone_code", name="uq_plot_geo_zone_code"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_geo_zone_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_geo_zone_plot", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_geo_zone_user", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_plot_geo_zones_farm_id", "plot_geo_zones", ["farm_id"])
    op.create_index("ix_plot_geo_zones_plot_id", "plot_geo_zones", ["plot_id"])

    op.create_table(
        "variable_rate_prescriptions",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("plot_id", pk_type, nullable=False),
        sa.Column("zone_id", pk_type, nullable=False),
        sa.Column("soil_test_id", pk_type, nullable=True),
        sa.Column("fertilizer_item_id", pk_type, nullable=True),
        sa.Column("created_by_id", pk_type, nullable=False),
        sa.Column("input_category", sa.String(40), nullable=False),
        sa.Column("target_rate_per_acre", sa.Numeric(10, 2), nullable=False),
        sa.Column("unit", sa.String(20), nullable=False, server_default="kg"),
        sa.Column("total_quantity_required", sa.Numeric(12, 2), nullable=False),
        sa.Column("estimated_cost", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("rationale", sa.String(300), nullable=False),
        sa.Column("applied_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_variable_rate_prescriptions"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_vra_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_vra_plot", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["zone_id"], ["plot_geo_zones.id"], name="fk_vra_zone", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["soil_test_id"], ["soil_tests.id"], name="fk_vra_soil", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["fertilizer_item_id"], ["fertilizer_inventory_items.id"], name="fk_vra_fert", ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_vra_user", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_vra_prescriptions_zone_id", "variable_rate_prescriptions", ["zone_id"])
    op.create_index("ix_vra_prescriptions_plot_id", "variable_rate_prescriptions", ["plot_id"])


def downgrade():
    op.drop_index("ix_vra_prescriptions_plot_id", table_name="variable_rate_prescriptions")
    op.drop_index("ix_vra_prescriptions_zone_id", table_name="variable_rate_prescriptions")
    op.drop_table("variable_rate_prescriptions")

    op.drop_index("ix_plot_geo_zones_plot_id", table_name="plot_geo_zones")
    op.drop_index("ix_plot_geo_zones_farm_id", table_name="plot_geo_zones")
    op.drop_table("plot_geo_zones")
