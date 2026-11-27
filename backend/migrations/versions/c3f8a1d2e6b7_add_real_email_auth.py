"""add real email authentication, server sessions, and database rate limits

Revision ID: c3f8a1d2e6b7
Revises: a172065f4008
Create Date: 2026-11-27 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import text


revision = "c3f8a1d2e6b7"
down_revision = "a172065f4008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Existing accounts predate mandatory email verification and remain usable.
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(sa.Column("email_verified", sa.Boolean(), nullable=True))
    op.execute("UPDATE users SET email_verified = true")
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.alter_column(
            "email_verified",
            existing_type=sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        )

    conflict = op.get_bind().execute(
        text("SELECT lower(email) AS normalized_email, count(*) AS total FROM users GROUP BY lower(email) HAVING count(*) > 1 LIMIT 1")
    ).first()
    if conflict:
        raise RuntimeError(
            "Cannot add case-insensitive email uniqueness: existing users contain conflicting emails; no data was deleted"
        )
    op.create_index("uq_users_email_lower", "users", [sa.func.lower(sa.column("email"))], unique=True)

    op.create_table(
        "auth_sessions",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("user_id", sa.String(length=32), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"], unique=False)
    op.create_index("ix_auth_sessions_token_hash", "auth_sessions", ["token_hash"], unique=True)

    op.create_table(
        "email_verification_codes",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("purpose", sa.String(length=20), nullable=False),
        sa.Column("code_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_sent_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_email_verification_codes_lookup",
        "email_verification_codes",
        ["email", "purpose", "created_at"],
        unique=False,
    )

    op.create_table(
        "auth_rate_limits",
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("identity", sa.String(length=320), nullable=False),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("action", "identity", "window_start"),
    )


def downgrade() -> None:
    op.drop_table("auth_rate_limits")
    op.drop_index("ix_email_verification_codes_lookup", table_name="email_verification_codes")
    op.drop_table("email_verification_codes")
    op.drop_index("ix_auth_sessions_token_hash", table_name="auth_sessions")
    op.drop_index("ix_auth_sessions_user_id", table_name="auth_sessions")
    op.drop_table("auth_sessions")
    op.drop_index("uq_users_email_lower", table_name="users")
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_column("email_verified")
