"""Phase 4 PR 19: government_schemes table.

Revision ID: 20261207_0017
Revises: 20261207_0016
Create Date: 20261207 23:45:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0017"
down_revision = "20261207_0016"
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
        "government_schemes",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("created_by_id", BIGINT_PK, nullable=True),
        sa.Column("scheme_code", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False, server_default="income_support"),
        sa.Column("ministry_or_agency", sa.String(length=140), nullable=False),
        sa.Column("state_scope", sa.String(length=80), nullable=False, server_default="All India"),
        sa.Column("subsidy_pct", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("max_benefit_amount", sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column("min_land_acres", sa.Numeric(precision=8, scale=2), nullable=False, server_default="0.00"),
        sa.Column("max_land_acres", sa.Numeric(precision=8, scale=2), nullable=True),
        sa.Column("required_irrigation_types_json", sa.Text(), nullable=True),
        sa.Column("target_crops_json", sa.Text(), nullable=True),
        sa.Column("required_documents_json", sa.Text(), nullable=True),
        sa.Column("application_deadline", sa.Date(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("benefits_summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], name="fk_schemes_creator_id", ondelete="SET NULL"),
        sa.UniqueConstraint("scheme_code", name="uq_government_schemes_code"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_government_schemes_created_by_id", "government_schemes", ["created_by_id"])
    op.create_index("ix_government_schemes_scheme_code", "government_schemes", ["scheme_code"], unique=True)
    op.create_index("ix_government_schemes_category", "government_schemes", ["category"])
    op.create_index("ix_government_schemes_state_scope", "government_schemes", ["state_scope"])
    op.create_index("ix_government_schemes_application_deadline", "government_schemes", ["application_deadline"])
    op.create_index("ix_government_schemes_is_active", "government_schemes", ["is_active"])


def downgrade():
    op.drop_index("ix_government_schemes_is_active", table_name="government_schemes")
    op.drop_index("ix_government_schemes_application_deadline", table_name="government_schemes")
    op.drop_index("ix_government_schemes_state_scope", table_name="government_schemes")
    op.drop_index("ix_government_schemes_category", table_name="government_schemes")
    op.drop_index("ix_government_schemes_scheme_code", table_name="government_schemes")
    op.drop_index("ix_government_schemes_created_by_id", table_name="government_schemes")
    op.drop_table("government_schemes")
