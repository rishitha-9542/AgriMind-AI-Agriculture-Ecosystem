"""Phase 4 PR 22: expert_availability_slots table.

Revision ID: 20261207_0020
Revises: 20261207_0019
Create Date: 20261207 23:59:30

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0020"
down_revision = "20261207_0019"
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
        "expert_availability_slots",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("expert_id", BIGINT_PK, nullable=False),
        sa.Column("day_of_week", sa.Integer(), nullable=False),
        sa.Column("start_time", sa.String(length=10), nullable=False),
        sa.Column("end_time", sa.String(length=10), nullable=False),
        sa.Column("consultation_mode", sa.String(length=30), nullable=False, server_default="chat"),
        sa.Column("max_sessions_per_day", sa.Integer(), nullable=False, server_default="4"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["expert_id"], ["users.id"], name="fk_exp_slot_user_id", ondelete="CASCADE"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_expert_availability_slots_expert_id", "expert_availability_slots", ["expert_id"])
    op.create_index("ix_expert_availability_slots_day_of_week", "expert_availability_slots", ["day_of_week"])


def downgrade():
    op.drop_index("ix_expert_availability_slots_day_of_week", table_name="expert_availability_slots")
    op.drop_index("ix_expert_availability_slots_expert_id", table_name="expert_availability_slots")
    op.drop_table("expert_availability_slots")
