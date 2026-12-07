"""Phase 4 Logistics Cold-Chain Excursion Alerts table."""

import sqlalchemy as sa
from alembic import op

revision = "20261207_0028"
down_revision = "20261207_0027"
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
        "logistics_cold_chain_alerts",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("shipment_id", pk_type, nullable=False),
        sa.Column("checkpoint_id", pk_type, nullable=True),
        sa.Column("acknowledged_by_id", pk_type, nullable=True),
        sa.Column("recorded_temp_c", sa.Numeric(5, 2), nullable=False),
        sa.Column("target_temp_c", sa.Numeric(5, 2), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False, server_default="warning"),
        sa.Column("status", sa.String(20), nullable=False, server_default="open"),
        sa.Column("resolution_notes", sa.String(300), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_logistics_cold_chain_alerts"),
        sa.ForeignKeyConstraint(
            ["shipment_id"], ["logistics_shipments.id"], name="fk_cold_alerts_shipment", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["checkpoint_id"], ["shipment_checkpoints.id"], name="fk_cold_alerts_checkpoint", ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["acknowledged_by_id"], ["users.id"], name="fk_cold_alerts_user", ondelete="SET NULL"
        ),
        **_table_kwargs(),
    )
    op.create_index("ix_logistics_cold_chain_alerts_shipment_id", "logistics_cold_chain_alerts", ["shipment_id"])
    op.create_index("ix_logistics_cold_chain_alerts_severity", "logistics_cold_chain_alerts", ["severity"])
    op.create_index("ix_logistics_cold_chain_alerts_status", "logistics_cold_chain_alerts", ["status"])


def downgrade():
    op.drop_table("logistics_cold_chain_alerts")
