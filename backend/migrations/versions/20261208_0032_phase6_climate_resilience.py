"""Phase 6 Climate Risk Assessments & Contingency Plans migration."""

import sqlalchemy as sa
from alembic import op

revision = "20261208_0032"
down_revision = "20261208_0031"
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
        "climate_risk_assessments",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("assessed_by_id", pk_type, nullable=False),
        sa.Column("season", sa.String(30), nullable=False),
        sa.Column("assessment_year", sa.Integer(), nullable=False),
        sa.Column("drought_risk_score", sa.Numeric(5, 2), nullable=False),
        sa.Column("flood_risk_score", sa.Numeric(5, 2), nullable=False),
        sa.Column("heatwave_risk_score", sa.Numeric(5, 2), nullable=False),
        sa.Column("frost_risk_score", sa.Numeric(5, 2), nullable=False),
        sa.Column("resilience_score", sa.Numeric(5, 2), nullable=False),
        sa.Column("risk_tier", sa.String(20), nullable=False),
        sa.Column("water_buffer_days", sa.Numeric(6, 1), nullable=False, server_default="0.0"),
        sa.Column("recommendations_json", sa.JSON(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_climate_risk_assessments"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_climate_assess_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["assessed_by_id"], ["users.id"], name="fk_climate_assess_user", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_climate_assess_farm_id", "climate_risk_assessments", ["farm_id"])
    op.create_index("ix_climate_assess_season", "climate_risk_assessments", ["season"])

    op.create_table(
        "climate_contingency_plans",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("assessment_id", pk_type, nullable=True),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("created_by_id", pk_type, nullable=False),
        sa.Column("hazard_type", sa.String(40), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("trigger_condition", sa.String(220), nullable=False),
        sa.Column("action_checklist_json", sa.JSON(), nullable=False),
        sa.Column("estimated_cost", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("mitigation_status", sa.String(20), nullable=False, server_default="planned"),
        sa.Column("activated_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("outcome_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_climate_contingency_plans"),
        sa.ForeignKeyConstraint(
            ["assessment_id"], ["climate_risk_assessments.id"], name="fk_climate_plan_assess", ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_climate_plan_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_climate_plan_user", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_climate_plans_farm_id", "climate_contingency_plans", ["farm_id"])
    op.create_index("ix_climate_plans_status", "climate_contingency_plans", ["mitigation_status"])


def downgrade():
    op.drop_index("ix_climate_plans_status", table_name="climate_contingency_plans")
    op.drop_index("ix_climate_plans_farm_id", table_name="climate_contingency_plans")
    op.drop_table("climate_contingency_plans")

    op.drop_index("ix_climate_assess_season", table_name="climate_risk_assessments")
    op.drop_index("ix_climate_assess_farm_id", table_name="climate_risk_assessments")
    op.drop_table("climate_risk_assessments")
