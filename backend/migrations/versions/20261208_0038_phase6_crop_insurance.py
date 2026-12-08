"""Phase 6 Crop Insurance Policies & Claims migration."""

import sqlalchemy as sa
from alembic import op

revision = "20261208_0038"
down_revision = "20261208_0037"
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
        "crop_insurance_policies",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("plot_id", pk_type, nullable=True),
        sa.Column("created_by_id", pk_type, nullable=False),
        sa.Column("policy_number", sa.String(40), nullable=False),
        sa.Column("insurer_name", sa.String(140), nullable=False),
        sa.Column("scheme_name", sa.String(140), nullable=False),
        sa.Column("crop_name", sa.String(100), nullable=False),
        sa.Column("coverage_type", sa.String(40), nullable=False, server_default="comprehensive"),
        sa.Column("sum_insured", sa.Numeric(14, 2), nullable=False),
        sa.Column("premium_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("farmer_premium_share", sa.Numeric(12, 2), nullable=False),
        sa.Column("subsidy_amount", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("threshold_rainfall_deficit_pct", sa.Numeric(5, 2), nullable=False, server_default="30.00"),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_crop_insurance_policies"),
        sa.UniqueConstraint("policy_number", name="uq_crop_insurance_policy_num"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_ins_policy_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_ins_policy_plot", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_ins_policy_user", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_crop_ins_policies_farm_id", "crop_insurance_policies", ["farm_id"])
    op.create_index("ix_crop_ins_policies_status", "crop_insurance_policies", ["status"])

    op.create_table(
        "insurance_claims",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("policy_id", pk_type, nullable=False),
        sa.Column("farm_id", pk_type, nullable=False),
        sa.Column("weather_advisory_id", pk_type, nullable=True),
        sa.Column("finance_tx_id", pk_type, nullable=True),
        sa.Column("filed_by_id", pk_type, nullable=False),
        sa.Column("claim_number", sa.String(40), nullable=False),
        sa.Column("loss_cause", sa.String(40), nullable=False),
        sa.Column("incident_date", sa.Date(), nullable=False),
        sa.Column("estimated_yield_loss_pct", sa.Numeric(5, 2), nullable=False),
        sa.Column("claim_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("approved_payout", sa.Numeric(14, 2), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="submitted"),
        sa.Column("assessment_notes", sa.Text(), nullable=True),
        sa.Column("settled_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_insurance_claims"),
        sa.UniqueConstraint("claim_number", name="uq_insurance_claim_num"),
        sa.ForeignKeyConstraint(
            ["policy_id"], ["crop_insurance_policies.id"], name="fk_ins_claim_policy", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_ins_claim_farm", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["weather_advisory_id"], ["weather_advisories.id"], name="fk_ins_claim_adv", ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["finance_tx_id"], ["finance_transactions.id"], name="fk_ins_claim_fin_tx", ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["filed_by_id"], ["users.id"], name="fk_ins_claim_user", ondelete="RESTRICT"),
        **_table_kwargs(),
    )
    op.create_index("ix_insurance_claims_policy_id", "insurance_claims", ["policy_id"])
    op.create_index("ix_insurance_claims_status", "insurance_claims", ["status"])


def downgrade():
    op.drop_index("ix_insurance_claims_status", table_name="insurance_claims")
    op.drop_index("ix_insurance_claims_policy_id", table_name="insurance_claims")
    op.drop_table("insurance_claims")

    op.drop_index("ix_crop_ins_policies_status", table_name="crop_insurance_policies")
    op.drop_index("ix_crop_ins_policies_farm_id", table_name="crop_insurance_policies")
    op.drop_table("crop_insurance_policies")
