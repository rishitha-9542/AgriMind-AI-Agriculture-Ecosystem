"""Phase 3 PR 2: soil_lab_reports table.

Revision ID: 20261207_0004
Revises: 20261207_0003
Create Date: 20261207 20:30:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0004"
down_revision = "20261207_0003"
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
        "soil_lab_reports",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("farm_id", BIGINT_PK, nullable=False),
        sa.Column("plot_id", BIGINT_PK, nullable=False),
        sa.Column("soil_test_id", BIGINT_PK, nullable=True),
        sa.Column("uploaded_by_id", BIGINT_PK, nullable=True),
        sa.Column("verified_by_id", BIGINT_PK, nullable=True),
        sa.Column("report_code", sa.String(length=50), nullable=False),
        sa.Column("lab_name", sa.String(length=150), nullable=False),
        sa.Column("lab_accreditation_no", sa.String(length=80), nullable=True),
        sa.Column("technician_name", sa.String(length=120), nullable=True),
        sa.Column("received_date", sa.Date(), nullable=True),
        sa.Column("report_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="pending"),
        sa.Column("verification_notes", sa.Text(), nullable=True),
        sa.Column("verified_at", sa.DateTime(), nullable=True),
        sa.Column("attachment_filename", sa.String(length=255), nullable=True),
        sa.Column("original_filename", sa.String(length=255), nullable=True),
        sa.Column("mime_type", sa.String(length=100), nullable=True),
        sa.Column("file_size_bytes", sa.Integer(), nullable=True),
        sa.Column("summary_findings", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_soil_lab_reports_farm_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_soil_lab_reports_plot_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["soil_test_id"], ["soil_tests.id"], name="fk_soil_lab_reports_soil_test_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["uploaded_by_id"], ["users.id"], name="fk_soil_lab_reports_uploaded_by_id", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["verified_by_id"], ["users.id"], name="fk_soil_lab_reports_verified_by_id", ondelete="SET NULL"),
        sa.UniqueConstraint("report_code", name="uq_soil_lab_reports_report_code"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_soil_lab_reports_farm_id", "soil_lab_reports", ["farm_id"])
    op.create_index("ix_soil_lab_reports_plot_id", "soil_lab_reports", ["plot_id"])
    op.create_index("ix_soil_lab_reports_soil_test_id", "soil_lab_reports", ["soil_test_id"])
    op.create_index("ix_soil_lab_reports_uploaded_by_id", "soil_lab_reports", ["uploaded_by_id"])
    op.create_index("ix_soil_lab_reports_verified_by_id", "soil_lab_reports", ["verified_by_id"])
    op.create_index("ix_soil_lab_reports_report_code", "soil_lab_reports", ["report_code"], unique=True)
    op.create_index("ix_soil_lab_reports_report_date", "soil_lab_reports", ["report_date"])
    op.create_index("ix_soil_lab_reports_status", "soil_lab_reports", ["status"])


def downgrade():
    op.drop_index("ix_soil_lab_reports_status", table_name="soil_lab_reports")
    op.drop_index("ix_soil_lab_reports_report_date", table_name="soil_lab_reports")
    op.drop_index("ix_soil_lab_reports_report_code", table_name="soil_lab_reports")
    op.drop_index("ix_soil_lab_reports_verified_by_id", table_name="soil_lab_reports")
    op.drop_index("ix_soil_lab_reports_uploaded_by_id", table_name="soil_lab_reports")
    op.drop_index("ix_soil_lab_reports_soil_test_id", table_name="soil_lab_reports")
    op.drop_index("ix_soil_lab_reports_plot_id", table_name="soil_lab_reports")
    op.drop_index("ix_soil_lab_reports_farm_id", table_name="soil_lab_reports")
    op.drop_table("soil_lab_reports")
