"""Phase 1 core tables: roles, users, profiles, tokens, audit logs, farms, plots, and plot history.

Revision ID: 20261207_0001
Revises:
Create Date: 2026-12-07 16:20:00

"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "20261207_0001"
down_revision = None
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
        "roles",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("display_name", sa.String(length=80), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.Column("permissions_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("name", name="uq_roles_name"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_roles_name", "roles", ["name"], unique=True)

    op.create_table(
        "users",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("role_id", BIGINT_PK, nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("is_verified", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("last_login_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], name="fk_users_role_id", ondelete="RESTRICT"),
        sa.UniqueConstraint("email", name="uq_users_email"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_users_role_id", "users", ["role_id"])
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_is_active", "users", ["is_active"])

    op.create_table(
        "user_profiles",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", BIGINT_PK, nullable=False),
        sa.Column("phone", sa.String(length=30), nullable=True),
        sa.Column("alternate_phone", sa.String(length=30), nullable=True),
        sa.Column("address_line1", sa.String(length=255), nullable=True),
        sa.Column("address_line2", sa.String(length=255), nullable=True),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("district", sa.String(length=100), nullable=True),
        sa.Column("state", sa.String(length=100), nullable=True),
        sa.Column("postal_code", sa.String(length=20), nullable=True),
        sa.Column("country", sa.String(length=100), nullable=False, server_default="India"),
        sa.Column("profile_image_path", sa.String(length=500), nullable=True),
        sa.Column("bio", sa.Text(), nullable=True),
        sa.Column("preferred_language", sa.String(length=20), nullable=False, server_default="en"),
        sa.Column("notification_preferences_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_user_profiles_user_id", ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", name="uq_user_profiles_user_id"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_user_profiles_user_id", "user_profiles", ["user_id"], unique=True)

    op.create_table(
        "refresh_tokens",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", BIGINT_PK, nullable=False),
        sa.Column("jti", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("revoked_at", sa.DateTime(), nullable=True),
        sa.Column("ip_address", sa.String(length=45), nullable=True),
        sa.Column("user_agent", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_refresh_tokens_user_id", ondelete="CASCADE"),
        sa.UniqueConstraint("jti", name="uq_refresh_tokens_jti"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_refresh_tokens_user_id", "refresh_tokens", ["user_id"])
    op.create_index("ix_refresh_tokens_jti", "refresh_tokens", ["jti"], unique=True)
    op.create_index("ix_refresh_tokens_expires_at", "refresh_tokens", ["expires_at"])

    op.create_table(
        "password_reset_tokens",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", BIGINT_PK, nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("used_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_password_reset_tokens_user_id", ondelete="CASCADE"),
        sa.UniqueConstraint("token_hash", name="uq_password_reset_tokens_hash"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_password_reset_tokens_user_id", "password_reset_tokens", ["user_id"])
    op.create_index("ix_password_reset_tokens_token_hash", "password_reset_tokens", ["token_hash"], unique=True)

    op.create_table(
        "audit_logs",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("actor_user_id", BIGINT_PK, nullable=True),
        sa.Column("actor_email", sa.String(length=255), nullable=True),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="success"),
        sa.Column("details_json", sa.JSON(), nullable=True),
        sa.Column("ip_address", sa.String(length=45), nullable=True),
        sa.Column("user_agent", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], name="fk_audit_logs_actor_user_id", ondelete="SET NULL"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_audit_logs_actor_user_id", "audit_logs", ["actor_user_id"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_entity_type", "audit_logs", ["entity_type"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])

    op.create_table(
        "farms",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("owner_id", BIGINT_PK, nullable=False),
        sa.Column("assigned_officer_id", BIGINT_PK, nullable=True),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("farm_code", sa.String(length=40), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("location_address", sa.String(length=255), nullable=True),
        sa.Column("village_or_city", sa.String(length=100), nullable=True),
        sa.Column("district", sa.String(length=100), nullable=False),
        sa.Column("state", sa.String(length=100), nullable=False),
        sa.Column("country", sa.String(length=100), nullable=False, server_default="India"),
        sa.Column("latitude", sa.Numeric(precision=9, scale=6), nullable=True),
        sa.Column("longitude", sa.Numeric(precision=9, scale=6), nullable=True),
        sa.Column("total_area_acres", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("primary_water_source", sa.String(length=80), nullable=True),
        sa.Column("ownership_type", sa.String(length=40), nullable=False, server_default="owned"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], name="fk_farms_owner_id", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["assigned_officer_id"],
            ["users.id"],
            name="fk_farms_assigned_officer_id",
            ondelete="SET NULL",
        ),
        sa.UniqueConstraint("farm_code", name="uq_farms_farm_code"),
        sa.UniqueConstraint("owner_id", "name", name="uq_farms_owner_name"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_farms_owner_id", "farms", ["owner_id"])
    op.create_index("ix_farms_assigned_officer_id", "farms", ["assigned_officer_id"])
    op.create_index("ix_farms_farm_code", "farms", ["farm_code"], unique=True)
    op.create_index("ix_farms_district", "farms", ["district"])
    op.create_index("ix_farms_state", "farms", ["state"])
    op.create_index("ix_farms_is_active", "farms", ["is_active"])

    op.create_table(
        "farm_plots",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("farm_id", BIGINT_PK, nullable=False),
        sa.Column("plot_code", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("length_meters", sa.Numeric(precision=8, scale=2), nullable=True),
        sa.Column("width_meters", sa.Numeric(precision=8, scale=2), nullable=True),
        sa.Column("area_acres", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("soil_type", sa.String(length=80), nullable=False),
        sa.Column("irrigation_type", sa.String(length=80), nullable=False),
        sa.Column("current_crop", sa.String(length=100), nullable=True),
        sa.Column("crop_variety", sa.String(length=100), nullable=True),
        sa.Column("planting_date", sa.Date(), nullable=True),
        sa.Column("expected_harvest_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="active"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["farm_id"], ["farms.id"], name="fk_farm_plots_farm_id", ondelete="CASCADE"),
        sa.UniqueConstraint("farm_id", "plot_code", name="uq_farm_plots_farm_code"),
        **MYSQL_OPTS,
    )
    op.create_index("ix_farm_plots_farm_id", "farm_plots", ["farm_id"])
    op.create_index("ix_farm_plots_soil_type", "farm_plots", ["soil_type"])
    op.create_index("ix_farm_plots_irrigation_type", "farm_plots", ["irrigation_type"])
    op.create_index("ix_farm_plots_status", "farm_plots", ["status"])

    op.create_table(
        "plot_histories",
        sa.Column("id", BIGINT_PK, primary_key=True, autoincrement=True),
        sa.Column("plot_id", BIGINT_PK, nullable=False),
        sa.Column("changed_by_id", BIGINT_PK, nullable=True),
        sa.Column("event_type", sa.String(length=60), nullable=False),
        sa.Column("previous_status", sa.String(length=40), nullable=True),
        sa.Column("new_status", sa.String(length=40), nullable=True),
        sa.Column("previous_crop", sa.String(length=100), nullable=True),
        sa.Column("new_crop", sa.String(length=100), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["plot_id"], ["farm_plots.id"], name="fk_plot_histories_plot_id", ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["changed_by_id"],
            ["users.id"],
            name="fk_plot_histories_changed_by_id",
            ondelete="SET NULL",
        ),
        **MYSQL_OPTS,
    )
    op.create_index("ix_plot_histories_plot_id", "plot_histories", ["plot_id"])
    op.create_index("ix_plot_histories_created_at", "plot_histories", ["created_at"])


def downgrade():
    op.drop_index("ix_plot_histories_created_at", table_name="plot_histories")
    op.drop_index("ix_plot_histories_plot_id", table_name="plot_histories")
    op.drop_table("plot_histories")

    op.drop_index("ix_farm_plots_status", table_name="farm_plots")
    op.drop_index("ix_farm_plots_irrigation_type", table_name="farm_plots")
    op.drop_index("ix_farm_plots_soil_type", table_name="farm_plots")
    op.drop_index("ix_farm_plots_farm_id", table_name="farm_plots")
    op.drop_table("farm_plots")

    op.drop_index("ix_farms_is_active", table_name="farms")
    op.drop_index("ix_farms_state", table_name="farms")
    op.drop_index("ix_farms_district", table_name="farms")
    op.drop_index("ix_farms_farm_code", table_name="farms")
    op.drop_index("ix_farms_assigned_officer_id", table_name="farms")
    op.drop_index("ix_farms_owner_id", table_name="farms")
    op.drop_table("farms")

    op.drop_index("ix_audit_logs_created_at", table_name="audit_logs")
    op.drop_index("ix_audit_logs_entity_type", table_name="audit_logs")
    op.drop_index("ix_audit_logs_action", table_name="audit_logs")
    op.drop_index("ix_audit_logs_actor_user_id", table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_index("ix_password_reset_tokens_token_hash", table_name="password_reset_tokens")
    op.drop_index("ix_password_reset_tokens_user_id", table_name="password_reset_tokens")
    op.drop_table("password_reset_tokens")

    op.drop_index("ix_refresh_tokens_expires_at", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_jti", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_user_id", table_name="refresh_tokens")
    op.drop_table("refresh_tokens")

    op.drop_index("ix_user_profiles_user_id", table_name="user_profiles")
    op.drop_table("user_profiles")

    op.drop_index("ix_users_is_active", table_name="users")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_index("ix_users_role_id", table_name="users")
    op.drop_table("users")

    op.drop_index("ix_roles_name", table_name="roles")
    op.drop_table("roles")
