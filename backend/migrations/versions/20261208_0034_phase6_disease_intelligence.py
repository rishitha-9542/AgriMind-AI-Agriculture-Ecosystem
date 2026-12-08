"""Phase 6 Regional Disease Outbreak Alerts & Preventive Spray Protocols migration."""

import sqlalchemy as sa
from alembic import op

revision = "20261208_0034"
down_revision = "20261208_0033"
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
        "disease_outbreak_alerts",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("farm_id", pk_type, nullable=True),
        sa.Column("detected_by_id", pk_type, nullable=False),
        sa.Column("district", sa.String(100), nullable=False),
        sa.Column("state", sa.String(100), nullable=False),
        sa.Column("crop_name", sa.String(100), nullable=False),
        sa.Column("disease_name", sa.String(140), nullable=False),
        sa.Column("confirmed_cases_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("epidemic_risk_score", sa.Numeric(5, 2), nullable=False),
        sa.Column("weather_risk_factor", sa.Numeric(4, 2), nullable=False, server_default="1.00"),
        sa.Column("severity_tier", sa.String(20), nullable=False, server_default="moderate"),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("advisory_summary", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_disease_outbreak_alerts"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_outbreak_farm", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["detected_by_id"], ["users.id"], name="fk_outbreak_user", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_disease_outbreak_district", "disease_outbreak_alerts", ["district"])
    op.create_index("ix_disease_outbreak_status", "disease_outbreak_alerts", ["status"])

    op.create_table(
        "preventive_spray_protocols",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("plot_id", pk_type, nullable=True),
        sa.Column("outbreak_alert_id", pk_type, nullable=True),
        sa.Column("created_by_id", pk_type, nullable=False),
        sa.Column("crop_name", sa.String(100), nullable=False),
        sa.Column("target_disease", sa.String(140), nullable=False),
        sa.Column("protocol_name", sa.String(160), nullable=False),
        sa.Column("application_steps_json", sa.JSON(), nullable=False),
        sa.Column("frac_codes_used_json", sa.JSON(), nullable=False),
        sa.Column("spray_window_status", sa.String(20), nullable=False, server_default="optimal"),
        sa.Column("completed_steps_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_steps_count", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("status", sa.String(20), nullable=False, server_default="planned"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_preventive_spray_protocols"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_spray_proto_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_spray_proto_plot", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["outbreak_alert_id"], ["disease_outbreak_alerts.id"], name="fk_spray_proto_alert", ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_spray_proto_user", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_spray_protocols_farm_id", "preventive_spray_protocols", ["farm_id"])


def downgrade():
    op.drop_index("ix_spray_protocols_farm_id", table_name="preventive_spray_protocols")
    op.drop_table("preventive_spray_protocols")

    op.drop_index("ix_disease_outbreak_status", table_name="disease_outbreak_alerts")
    op.drop_index("ix_disease_outbreak_district", table_name="disease_outbreak_alerts")
    op.drop_table("disease_outbreak_alerts")
