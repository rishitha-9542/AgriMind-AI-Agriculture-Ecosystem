"""Phase 4 Government Schemes Bookmarks and Application Document Checklists tables."""

import sqlalchemy as sa
from alembic import op

revision = "20261207_0026"
down_revision = "20261207_0025"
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
        "scheme_bookmarks",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("user_id", pk_type, nullable=False),
        sa.Column("scheme_id", pk_type, nullable=False),
        sa.Column("reminder_notes", sa.String(300), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_scheme_bookmarks"),
        sa.UniqueConstraint("user_id", "scheme_id", name="uq_scheme_bookmark_user_scheme"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_scheme_bookmarks_user", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["scheme_id"], ["government_schemes.id"], name="fk_scheme_bookmarks_scheme", ondelete="CASCADE"),
        **_table_kwargs(),
    )
    op.create_index("ix_scheme_bookmarks_user_id", "scheme_bookmarks", ["user_id"])
    op.create_index("ix_scheme_bookmarks_scheme_id", "scheme_bookmarks", ["scheme_id"])

    op.create_table(
        "scheme_document_checks",
        sa.Column("id", pk_type, autoincrement=True, nullable=False),
        sa.Column("application_id", pk_type, nullable=False),
        sa.Column("verified_by_id", pk_type, nullable=True),
        sa.Column("document_name", sa.String(120), nullable=False),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("notes", sa.String(300), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_scheme_document_checks"),
        sa.ForeignKeyConstraint(["application_id"], ["scheme_applications.id"], name="fk_scheme_docs_app", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["verified_by_id"], ["users.id"], name="fk_scheme_docs_user", ondelete="SET NULL"),
        **_table_kwargs(),
    )
    op.create_index("ix_scheme_document_checks_application_id", "scheme_document_checks", ["application_id"])


def downgrade():
    op.drop_table("scheme_document_checks")
    op.drop_table("scheme_bookmarks")
