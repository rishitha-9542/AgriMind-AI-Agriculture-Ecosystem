"""Phase 6 Multi-Season Crop Rotation Plans & Seasons migration."""

import sqlalchemy as sa
from alembic import op

revision = "20261208_0033"
down_revision = "20261208_0032"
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
        "crop_rotation_plans",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("plot_id", pk_type, nullable=False),
        sa.Column("soil_test_id", pk_type, nullable=True),
        sa.Column("created_by_id", pk_type, nullable=False),
        sa.Column("plan_name", sa.String(140), nullable=False),
        sa.Column("planning_horizon_seasons", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("baseline_nitrogen", sa.Numeric(7, 2), nullable=False),
        sa.Column("baseline_phosphorus", sa.Numeric(7, 2), nullable=False),
        sa.Column("baseline_potassium", sa.Numeric(7, 2), nullable=False),
        sa.Column("baseline_ph", sa.Numeric(4, 2), nullable=False, server_default="6.8"),
        sa.Column("rotation_score", sa.Numeric(5, 2), nullable=False),
        sa.Column("nitrogen_credit_kg_ha", sa.Numeric(7, 2), nullable=False, server_default="0.0"),
        sa.Column("projected_net_margin", sa.Numeric(14, 2), nullable=False, server_default="0.00"),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("rationale_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_crop_rotation_plans"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_rot_plan_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_rot_plan_plot", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["soil_test_id"], ["soil_tests.id"], name="fk_rot_plan_soil", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_rot_plan_user", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_crop_rotation_plans_farm_id", "crop_rotation_plans", ["farm_id"])
    op.create_index("ix_crop_rotation_plans_plot_id", "crop_rotation_plans", ["plot_id"])

    op.create_table(
        "crop_rotation_seasons",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("plan_id", pk_type, nullable=False),
        sa.Column("season_index", sa.Integer(), nullable=False),
        sa.Column("season_label", sa.String(40), nullable=False),
        sa.Column("crop_name", sa.String(80), nullable=False),
        sa.Column("botanical_family", sa.String(80), nullable=False),
        sa.Column("expected_yield_t_ha", sa.Numeric(7, 2), nullable=False),
        sa.Column("estimated_revenue", sa.Numeric(14, 2), nullable=False),
        sa.Column("estimated_cost", sa.Numeric(14, 2), nullable=False),
        sa.Column("n_delta_kg_ha", sa.Numeric(7, 2), nullable=False),
        sa.Column("p_delta_kg_ha", sa.Numeric(7, 2), nullable=False),
        sa.Column("k_delta_kg_ha", sa.Numeric(7, 2), nullable=False),
        sa.Column("pest_break_bonus", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("advisory_notes", sa.String(300), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_crop_rotation_seasons"),
        sa.ForeignKeyConstraint(["plan_id"], ["crop_rotation_plans.id"], name="fk_rot_season_plan", ondelete="CASCADE"),
        **_table_kwargs(),
    )
    op.create_index("ix_crop_rotation_seasons_plan_id", "crop_rotation_seasons", ["plan_id"])


def downgrade():
    op.drop_index("ix_crop_rotation_seasons_plan_id", table_name="crop_rotation_seasons")
    op.drop_table("crop_rotation_seasons")

    op.drop_index("ix_crop_rotation_plans_plot_id", table_name="crop_rotation_plans")
    op.drop_index("ix_crop_rotation_plans_farm_id", table_name="crop_rotation_plans")
    op.drop_table("crop_rotation_plans")
