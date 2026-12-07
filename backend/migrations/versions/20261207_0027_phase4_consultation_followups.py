"""Phase 4 Consultation Follow-up Tasks table."""

import sqlalchemy as sa
from alembic import op

revision = "20261207_0027"
down_revision = "20261207_0026"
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
        "consultation_followup_tasks",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("consultation_id", pk_type, nullable=False),
        sa.Column("created_by_id", pk_type, nullable=True),
        sa.Column("task_title", sa.String(160), nullable=False),
        sa.Column("dosage_instruction", sa.String(255), nullable=True),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False, server_default="pending"),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_consultation_followup_tasks"),
        sa.ForeignKeyConstraint(
            ["consultation_id"], ["expert_consultations.id"], name="fk_followup_consultation", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_followup_creator", ondelete="SET NULL"),
        **_table_kwargs(),
    )
    op.create_index("ix_consultation_followup_tasks_consultation_id", "consultation_followup_tasks", ["consultation_id"])
    op.create_index("ix_consultation_followup_tasks_due_date", "consultation_followup_tasks", ["due_date"])
    op.create_index("ix_consultation_followup_tasks_status", "consultation_followup_tasks", ["status"])


def downgrade():
    op.drop_table("consultation_followup_tasks")
