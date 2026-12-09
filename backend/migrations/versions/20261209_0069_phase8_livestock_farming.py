"""Phase 8 PR #108: Dairy, livestock herds, milk yield, vet events, and feed rations.

Revision ID: 20261209_0069
Revises: 20261209_0068
Create Date: 2026-12-09
"""

from alembic import op
import sqlalchemy as sa


revision = "20261209_0069"
down_revision = "20261209_0068"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "livestock_herds",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("managed_by_id", sa.BigInteger(), nullable=False),
        sa.Column("herd_code", sa.String(length=40), nullable=False),
        sa.Column("species", sa.String(length=40), nullable=False),
        sa.Column("breed", sa.String(length=80), nullable=False),
        sa.Column("head_count", sa.Integer(), nullable=False),
        sa.Column("lactating_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("avg_body_weight_kg", sa.Numeric(7, 2), nullable=False, server_default="420"),
        sa.Column("housing_system", sa.String(length=40), nullable=False, server_default="loose_barn"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["managed_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("herd_code", name="uq_livestock_herd_code"),
    )
    op.create_index("ix_livestock_herds_farm_id", "livestock_herds", ["farm_id"])

    op.create_table(
        "milk_yield_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("herd_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("recorded_by_id", sa.BigInteger(), nullable=False),
        sa.Column("log_date", sa.Date(), nullable=False),
        sa.Column("shift", sa.String(length=20), nullable=False, server_default="combined"),
        sa.Column("liters_produced", sa.Numeric(9, 2), nullable=False),
        sa.Column("fat_pct", sa.Numeric(4, 2), nullable=False, server_default="4.2"),
        sa.Column("snf_pct", sa.Numeric(4, 2), nullable=False, server_default="8.5"),
        sa.Column("rate_per_liter_inr", sa.Numeric(8, 2), nullable=False, server_default="44"),
        sa.Column("gross_revenue_inr", sa.Numeric(12, 2), nullable=False),
        sa.Column("manure_compost_kg", sa.Numeric(9, 2), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["herd_id"], ["livestock_herds.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_milk_yield_logs_herd_id", "milk_yield_logs", ["herd_id"])
    op.create_index("ix_milk_yield_logs_log_date", "milk_yield_logs", ["log_date"])

    op.create_table(
        "veterinary_health_events",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("herd_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("recorded_by_id", sa.BigInteger(), nullable=False),
        sa.Column("event_type", sa.String(length=40), nullable=False),
        sa.Column("protocol_name", sa.String(length=120), nullable=False),
        sa.Column("event_date", sa.Date(), nullable=False),
        sa.Column("next_due_date", sa.Date(), nullable=True),
        sa.Column("animals_treated", sa.Integer(), nullable=False),
        sa.Column("withdrawal_days", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("cost_inr", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["herd_id"], ["livestock_herds.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["recorded_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_veterinary_health_events_herd_id", "veterinary_health_events", ["herd_id"])

    op.create_table(
        "feed_ration_plans",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("herd_id", sa.BigInteger(), nullable=False),
        sa.Column("farm_id", sa.BigInteger(), nullable=False),
        sa.Column("created_by_id", sa.BigInteger(), nullable=False),
        sa.Column("green_fodder_kg_head", sa.Numeric(6, 2), nullable=False),
        sa.Column("dry_fodder_kg_head", sa.Numeric(6, 2), nullable=False),
        sa.Column("concentrate_kg_head", sa.Numeric(6, 2), nullable=False),
        sa.Column("mineral_mix_g_head", sa.Numeric(6, 2), nullable=False, server_default="50"),
        sa.Column("dry_matter_intake_kg", sa.Numeric(7, 2), nullable=False),
        sa.Column("crude_protein_g", sa.Numeric(8, 2), nullable=False),
        sa.Column("daily_herd_feed_cost_inr", sa.Numeric(10, 2), nullable=False),
        sa.Column("ration_status", sa.String(length=30), nullable=False, server_default="balanced"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["herd_id"], ["livestock_herds.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_feed_ration_plans_herd_id", "feed_ration_plans", ["herd_id"])


def downgrade() -> None:
    op.drop_index("ix_feed_ration_plans_herd_id", table_name="feed_ration_plans")
    op.drop_table("feed_ration_plans")
    op.drop_index("ix_veterinary_health_events_herd_id", table_name="veterinary_health_events")
    op.drop_table("veterinary_health_events")
    op.drop_index("ix_milk_yield_logs_log_date", table_name="milk_yield_logs")
    op.drop_index("ix_milk_yield_logs_herd_id", table_name="milk_yield_logs")
    op.drop_table("milk_yield_logs")
    op.drop_index("ix_livestock_herds_farm_id", table_name="livestock_herds")
    op.drop_table("livestock_herds")
