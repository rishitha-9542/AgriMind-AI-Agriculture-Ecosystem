"""Phase 6 Field Scouting Missions & Observations migration."""

import sqlalchemy as sa
from alembic import op

revision = "20261208_0036"
down_revision = "20261208_0035"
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
        "scouting_missions",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("plot_id", pk_type, nullable=False),
        sa.Column("assigned_scout_id", pk_type, nullable=True),
        sa.Column("created_by_id", pk_type, nullable=False),
        sa.Column("signed_off_by_id", pk_type, nullable=True),
        sa.Column("mission_code", sa.String(40), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("target_focus", sa.String(40), nullable=False, server_default="pest_infestation"),
        sa.Column("scheduled_date", sa.Date(), nullable=False),
        sa.Column("priority", sa.String(20), nullable=False, server_default="normal"),
        sa.Column("status", sa.String(20), nullable=False, server_default="planned"),
        sa.Column("findings_summary", sa.Text(), nullable=True),
        sa.Column("signed_off_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_scouting_missions"),
        sa.UniqueConstraint("mission_code", name="uq_scouting_missions_code"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_scout_miss_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_scout_miss_plot", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["assigned_scout_id"], ["users.id"], name="fk_scout_miss_scout", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_scout_miss_user", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["signed_off_by_id"], ["users.id"], name="fk_scout_miss_signoff", ondelete="SET NULL"),
        **_table_kwargs(),
    )
    op.create_index("ix_scouting_missions_farm_id", "scouting_missions", ["farm_id"])
    op.create_index("ix_scouting_missions_plot_id", "scouting_missions", ["plot_id"])
    op.create_index("ix_scouting_missions_status", "scouting_missions", ["status"])

    op.create_table(
        "scouting_observations",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("mission_id", pk_type, nullable=False),
        sa.Column("zone_id", pk_type, nullable=True),
        sa.Column("recorded_by_id", pk_type, nullable=False),
        sa.Column("category", sa.String(40), nullable=False),
        sa.Column("severity_score", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("affected_area_pct", sa.Numeric(5, 2), nullable=False, server_default="10.00"),
        sa.Column("latitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("longitude", sa.Numeric(9, 6), nullable=True),
        sa.Column("recommended_intervention", sa.String(250), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_scouting_observations"),
        sa.ForeignKeyConstraint(["mission_id"], ["scouting_missions.id"], name="fk_scout_obs_mission", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["zone_id"], ["plot_geo_zones.id"], name="fk_scout_obs_zone", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], name="fk_scout_obs_user", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_scouting_obs_mission_id", "scouting_observations", ["mission_id"])
    op.create_index("ix_scouting_obs_category", "scouting_observations", ["category"])


def downgrade():
    op.drop_index("ix_scouting_obs_category", table_name="scouting_observations")
    op.drop_index("ix_scouting_obs_mission_id", table_name="scouting_observations")
    op.drop_table("scouting_observations")

    op.drop_index("ix_scouting_missions_status", table_name="scouting_missions")
    op.drop_index("ix_scouting_missions_plot_id", table_name="scouting_missions")
    op.drop_index("ix_scouting_missions_farm_id", table_name="scouting_missions")
    op.drop_table("scouting_missions")
