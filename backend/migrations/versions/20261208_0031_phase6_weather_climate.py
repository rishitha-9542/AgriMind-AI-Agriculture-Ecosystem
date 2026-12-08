"""Phase 6 Micro-Climate Weather Observations & Advisories migration."""

import sqlalchemy as sa
from alembic import op

revision = "20261208_0031"
down_revision = "20261208_0030"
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
        "weather_observations",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("recorded_by_id", pk_type, nullable=False),
        sa.Column("observed_date", sa.Date(), nullable=False),
        sa.Column("record_kind", sa.String(20), nullable=False, server_default="observed"),
        sa.Column("source", sa.String(40), nullable=False, server_default="farm_station"),
        sa.Column("temp_min_c", sa.Numeric(5, 2), nullable=False),
        sa.Column("temp_max_c", sa.Numeric(5, 2), nullable=False),
        sa.Column("humidity_pct", sa.Numeric(5, 2), nullable=False),
        sa.Column("rainfall_mm", sa.Numeric(7, 2), nullable=False, server_default="0.00"),
        sa.Column("wind_speed_kmh", sa.Numeric(6, 2), nullable=False, server_default="6.00"),
        sa.Column("solar_radiation_mj_m2", sa.Numeric(6, 2), nullable=True),
        sa.Column("et0_mm_day", sa.Numeric(6, 2), nullable=False),
        sa.Column("gdd_base10", sa.Numeric(6, 2), nullable=False),
        sa.Column("heat_stress_index", sa.Numeric(6, 2), nullable=False),
        sa.Column("spray_window_status", sa.String(20), nullable=False, server_default="optimal"),
        sa.Column("notes", sa.String(300), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_weather_observations"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_weather_obs_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], name="fk_weather_obs_user", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_weather_obs_farm_date", "weather_observations", ["farm_id", "observed_date"])
    op.create_index("ix_weather_observations_spray", "weather_observations", ["spray_window_status"])

    op.create_table(
        "weather_advisories",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("plot_id", pk_type, nullable=True),
        sa.Column("observation_id", pk_type, nullable=True),
        sa.Column("issued_by_id", pk_type, nullable=False),
        sa.Column("acknowledged_by_id", pk_type, nullable=True),
        sa.Column("advisory_type", sa.String(40), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False, server_default="warning"),
        sa.Column("valid_from", sa.Date(), nullable=False),
        sa.Column("valid_until", sa.Date(), nullable=False),
        sa.Column("headline", sa.String(180), nullable=False),
        sa.Column("recommended_action", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("acknowledged_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_weather_advisories"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_weather_adv_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_weather_adv_plot", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["observation_id"], ["weather_observations.id"], name="fk_weather_adv_obs", ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["issued_by_id"], ["users.id"], name="fk_weather_adv_user", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["acknowledged_by_id"], ["users.id"], name="fk_weather_adv_ack", ondelete="SET NULL"
        ),
        **_table_kwargs(),
    )
    op.create_index("ix_weather_advisories_farm_id", "weather_advisories", ["farm_id"])
    op.create_index("ix_weather_advisories_status", "weather_advisories", ["status"])


def downgrade():
    op.drop_index("ix_weather_advisories_status", table_name="weather_advisories")
    op.drop_index("ix_weather_advisories_farm_id", table_name="weather_advisories")
    op.drop_table("weather_advisories")

    op.drop_index("ix_weather_observations_spray", table_name="weather_observations")
    op.drop_index("ix_weather_obs_farm_date", table_name="weather_observations")
    op.drop_table("weather_observations")
