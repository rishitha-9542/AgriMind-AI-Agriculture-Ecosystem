"""Phase 8 PR #106: Satellite passes, plot vegetation indices, and drone flight plans.

Revision ID: 20261209_0068
Revises: 20261208_0067
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_0068"
down_revision = "20261208_0067"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "satellite_pass_records",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("recorded_by_id", sa.BigInteger(), nullable=False),
        sa.Column("provider", sa.String(length=50), nullable=False, server_default="Sentinel-2-L2A"),
        sa.Column("tile_id", sa.String(length=60), nullable=False),
        sa.Column("captured_at", sa.DateTime(), nullable=False),
        sa.Column("cloud_cover_pct", sa.Numeric(5, 2), nullable=False, server_default="0"),
        sa.Column("sun_elevation_deg", sa.Numeric(5, 2), nullable=False, server_default="52"),
        sa.Column("spatial_resolution_m", sa.Numeric(6, 2), nullable=False, server_default="10"),
        sa.Column("qa_status", sa.String(length=30), nullable=False, server_default="usable"),
        sa.Column("bands_meta_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_satellite_pass_records_farm_id", "satellite_pass_records", ["farm_id"])
    op.create_index("ix_satellite_pass_records_captured_at", "satellite_pass_records", ["captured_at"])

    op.create_table(
        "plot_vegetation_indices",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("pass_id", sa.BigInteger(), nullable=True),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("plot_id", sa.BigInteger(), nullable=False),
        sa.Column("days_after_sowing", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("ndvi_mean", sa.Numeric(6, 4), nullable=False),
        sa.Column("ndre_mean", sa.Numeric(6, 4), nullable=False),
        sa.Column("evi_mean", sa.Numeric(6, 4), nullable=False),
        sa.Column("ndwi_mean", sa.Numeric(6, 4), nullable=False),
        sa.Column("ndvi_std", sa.Numeric(6, 4), nullable=False, server_default="0"),
        sa.Column("valid_pixel_pct", sa.Numeric(5, 2), nullable=False, server_default="100"),
        sa.Column("dominant_vigor_class", sa.String(length=45), nullable=False),
        sa.Column("stress_hotspots_json", sa.JSON(), nullable=False),
        sa.Column("vigor_distribution_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["pass_id"], ["satellite_pass_records.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_plot_vegetation_indices_plot_id", "plot_vegetation_indices", ["plot_id"])
    op.create_index("ix_plot_vegetation_indices_farm_id", "plot_vegetation_indices", ["farm_id"])

    op.create_table(
        "drone_flight_plans",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("plot_id", sa.BigInteger(), nullable=False),
        sa.Column("created_by_id", sa.BigInteger(), nullable=False),
        sa.Column("mission_code", sa.String(length=40), nullable=False),
        sa.Column("mission_type", sa.String(length=40), nullable=False, server_default="multispectral_survey"),
        sa.Column("altitude_m", sa.Numeric(6, 2), nullable=False, server_default="45"),
        sa.Column("swath_width_m", sa.Numeric(6, 2), nullable=False, server_default="18"),
        sa.Column("overlap_pct", sa.Numeric(5, 2), nullable=False, server_default="75"),
        sa.Column("cruise_speed_ms", sa.Numeric(5, 2), nullable=False, server_default="6.5"),
        sa.Column("estimated_flight_minutes", sa.Numeric(7, 2), nullable=False),
        sa.Column("battery_packs_required", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("scheduled_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="planned"),
        sa.Column("waypoints_summary_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("mission_code", name="uq_drone_flight_mission_code"),
    )
    op.create_index("ix_drone_flight_plans_plot_id", "drone_flight_plans", ["plot_id"])
    op.create_index("ix_drone_flight_plans_scheduled_date", "drone_flight_plans", ["scheduled_date"])


def downgrade() -> None:
    op.drop_index("ix_drone_flight_plans_scheduled_date", table_name="drone_flight_plans")
    op.drop_index("ix_drone_flight_plans_plot_id", table_name="drone_flight_plans")
    op.drop_table("drone_flight_plans")
    op.drop_index("ix_plot_vegetation_indices_farm_id", table_name="plot_vegetation_indices")
    op.drop_index("ix_plot_vegetation_indices_plot_id", table_name="plot_vegetation_indices")
    op.drop_table("plot_vegetation_indices")
    op.drop_index("ix_satellite_pass_records_captured_at", table_name="satellite_pass_records")
    op.drop_index("ix_satellite_pass_records_farm_id", table_name="satellite_pass_records")
    op.drop_table("satellite_pass_records")
