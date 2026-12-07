"""Phase 4 PR 21: expert_consultations and consultation_messages tables.

Revision ID: 20261207_0019
Revises: 20261207_0018
Create Date: 20261207 23:59:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0019"
down_revision = "20261207_0018"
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
        "expert_consultations",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("farmer_id", BIGINT_PK, nullable=False),
        sa.Column("expert_id", BIGINT_PK, nullable=False),
        sa.Column("farm_id", BIGINT_PK, nullable=True),
        sa.Column("plot_id", BIGINT_PK, nullable=True),
        sa.Column("linked_disease_detection_id", BIGINT_PK, nullable=True),
        sa.Column("linked_soil_test_id", BIGINT_PK, nullable=True),
        sa.Column("consultation_code", sa.String(length=50), nullable=False),
        sa.Column("topic", sa.String(length=40), nullable=False, server_default="crop_disease"),
        sa.Column("mode", sa.String(length=30), nullable=False, server_default="chat"),
        sa.Column("subject", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("preferred_date", sa.Date(), nullable=False),
        sa.Column("preferred_time", sa.String(length=20), nullable=False, server_default="10:00"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="requested"),
        sa.Column("diagnosis_summary", sa.Text(), nullable=True),
        sa.Column("prescription_notes", sa.Text(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(), nullable=True),
        sa.Column("farmer_rating", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farmer_id"], ["users.id"], name="fk_con_farmer_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["expert_id"], ["users.id"], name="fk_con_expert_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_con_farm_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_con_plot_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["linked_disease_detection_id"], ["disease_detections.id"], name="fk_con_dis_id", ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["linked_soil_test_id"], ["soil_tests.id"], name="fk_con_soil_id", ondelete="SET NULL"),
        sa.UniqueConstraint("consultation_code", name="uq_expert_consultations_code"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_expert_consultations_farmer_id", "expert_consultations", ["farmer_id"])
    op.create_index("ix_expert_consultations_expert_id", "expert_consultations", ["expert_id"])
    op.create_index("ix_expert_consultations_farm_id", "expert_consultations", ["farm_id"])
    op.create_index("ix_expert_consultations_plot_id", "expert_consultations", ["plot_id"])
    op.create_index("ix_expert_consultations_consultation_code", "expert_consultations", ["consultation_code"], unique=True)
    op.create_index("ix_expert_consultations_topic", "expert_consultations", ["topic"])
    op.create_index("ix_expert_consultations_preferred_date", "expert_consultations", ["preferred_date"])
    op.create_index("ix_expert_consultations_status", "expert_consultations", ["status"])

    op.create_table(
        "consultation_messages",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("consultation_id", BIGINT_PK, nullable=False),
        sa.Column("sender_id", BIGINT_PK, nullable=False),
        sa.Column("message_text", sa.Text(), nullable=False),
        sa.Column("is_prescription", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("sent_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["consultation_id"], ["expert_consultations.id"], name="fk_con_msg_con_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["sender_id"], ["users.id"], name="fk_con_msg_sender_id", ondelete="CASCADE"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_consultation_messages_consultation_id", "consultation_messages", ["consultation_id"])
    op.create_index("ix_consultation_messages_sender_id", "consultation_messages", ["sender_id"])


def downgrade():
    op.drop_index("ix_consultation_messages_sender_id", table_name="consultation_messages")
    op.drop_index("ix_consultation_messages_consultation_id", table_name="consultation_messages")
    op.drop_table("consultation_messages")

    op.drop_index("ix_expert_consultations_status", table_name="expert_consultations")
    op.drop_index("ix_expert_consultations_preferred_date", table_name="expert_consultations")
    op.drop_index("ix_expert_consultations_topic", table_name="expert_consultations")
    op.drop_index("ix_expert_consultations_consultation_code", table_name="expert_consultations")
    op.drop_index("ix_expert_consultations_plot_id", table_name="expert_consultations")
    op.drop_index("ix_expert_consultations_farm_id", table_name="expert_consultations")
    op.drop_index("ix_expert_consultations_expert_id", table_name="expert_consultations")
    op.drop_index("ix_expert_consultations_farmer_id", table_name="expert_consultations")
    op.drop_table("expert_consultations")
