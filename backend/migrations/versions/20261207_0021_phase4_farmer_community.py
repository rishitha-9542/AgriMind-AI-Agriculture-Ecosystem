"""Phase 4 PR 23: community_posts, community_replies, and community_reactions tables.

Revision ID: 20261207_0021
Revises: 20261207_0020
Create Date: 20261208 00:10:00

"""

from alembic import op
import sqlalchemy as sa

revision = "20261207_0021"
down_revision = "20261207_0020"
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
        "community_posts",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("author_id", BIGINT_PK, nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False, server_default="general"),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("crop_tag", sa.String(length=60), nullable=True),
        sa.Column("region_tag", sa.String(length=80), nullable=True),
        sa.Column("is_resolved", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_pinned", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("upvotes_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("replies_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], name="fk_comm_post_author_id", ondelete="CASCADE"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_community_posts_author_id", "community_posts", ["author_id"])
    op.create_index("ix_community_posts_category", "community_posts", ["category"])
    op.create_index("ix_community_posts_crop_tag", "community_posts", ["crop_tag"])
    op.create_index("ix_community_posts_is_resolved", "community_posts", ["is_resolved"])

    op.create_table(
        "community_replies",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("post_id", BIGINT_PK, nullable=False),
        sa.Column("author_id", BIGINT_PK, nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("is_verified_answer", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("upvotes_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["post_id"], ["community_posts.id"], name="fk_comm_rep_post_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], name="fk_comm_rep_author_id", ondelete="CASCADE"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_community_replies_post_id", "community_replies", ["post_id"])
    op.create_index("ix_community_replies_author_id", "community_replies", ["author_id"])

    op.create_table(
        "community_reactions",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("post_id", BIGINT_PK, nullable=False),
        sa.Column("user_id", BIGINT_PK, nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["post_id"], ["community_posts.id"], name="fk_comm_react_post_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_comm_react_user_id", ondelete="CASCADE"),
        sa.UniqueConstraint("post_id", "user_id", name="uq_comm_react_post_user"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_community_reactions_post_id", "community_reactions", ["post_id"])
    op.create_index("ix_community_reactions_user_id", "community_reactions", ["user_id"])


def downgrade():
    op.drop_index("ix_community_reactions_user_id", table_name="community_reactions")
    op.drop_index("ix_community_reactions_post_id", table_name="community_reactions")
    op.drop_table("community_reactions")

    op.drop_index("ix_community_replies_author_id", table_name="community_replies")
    op.drop_index("ix_community_replies_post_id", table_name="community_replies")
    op.drop_table("community_replies")

    op.drop_index("ix_community_posts_is_resolved", table_name="community_posts")
    op.drop_index("ix_community_posts_crop_tag", table_name="community_posts")
    op.drop_index("ix_community_posts_category", table_name="community_posts")
    op.drop_index("ix_community_posts_author_id", table_name="community_posts")
    op.drop_table("community_posts")
