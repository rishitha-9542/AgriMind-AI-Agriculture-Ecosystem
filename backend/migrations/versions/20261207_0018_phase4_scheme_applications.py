"""Phase 4 PR 20: scheme_applications table.

Revision ID: 20261207_0018
Revises: 20261207_0017
Create Date: 20261207 23:55:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0018"
down_revision = "20261207_0017"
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
        "scheme_applications",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("scheme_id", BIGINT_PK, nullable=False),
        sa.Column("applicant_id", BIGINT_PK, nullable=False),
        sa.Column("farm_id", BIGINT_PK, nullable=False),
        sa.Column("reviewed_by_id", BIGINT_PK, nullable=True),
        sa.Column("application_code", sa.String(length=50), nullable=False),
        sa.Column("applied_date", sa.Date(), nullable=False),
        sa.Column("requested_benefit_amount", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("approved_amount", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("eligibility_score", sa.Integer(), nullable=False, server_default="100"),
        sa.Column("eligibility_matched_notes", sa.Text(), nullable=True),
        sa.Column("submitted_documents_json", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="submitted"),
        sa.Column("reviewer_notes", sa.Text(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(), nullable=True),
        sa.Column("disbursed_at", sa.DateTime(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["scheme_id"], ["government_schemes.id"], name="fk_sch_app_scheme_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["applicant_id"], ["users.id"], name="fk_sch_app_applicant_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_sch_app_farm_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["reviewed_by_id"], ["users.id"], name="fk_sch_app_reviewer_id", ondelete="SET NULL"),
        sa.UniqueConstraint("application_code", name="uq_scheme_applications_code"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_scheme_applications_scheme_id", "scheme_applications", ["scheme_id"])
    op.create_index("ix_scheme_applications_applicant_id", "scheme_applications", ["applicant_id"])
    op.create_index("ix_scheme_applications_farm_id", "scheme_applications", ["farm_id"])
    op.create_index("ix_scheme_applications_reviewed_by_id", "scheme_applications", ["reviewed_by_id"])
    op.create_index("ix_scheme_applications_application_code", "scheme_applications", ["application_code"], unique=True)
    op.create_index("ix_scheme_applications_applied_date", "scheme_applications", ["applied_date"])
    op.create_index("ix_scheme_applications_status", "scheme_applications", ["status"])


def downgrade():
    op.drop_index("ix_scheme_applications_status", table_name="scheme_applications")
    op.drop_index("ix_scheme_applications_applied_date", table_name="scheme_applications")
    op.drop_index("ix_scheme_applications_application_code", table_name="scheme_applications")
    op.drop_index("ix_scheme_applications_reviewed_by_id", table_name="scheme_applications")
    op.drop_index("ix_scheme_applications_farm_id", table_name="scheme_applications")
    op.drop_index("ix_scheme_applications_applicant_id", table_name="scheme_applications")
    op.drop_index("ix_scheme_applications_scheme_id", table_name="scheme_applications")
    op.drop_table("scheme_applications")
