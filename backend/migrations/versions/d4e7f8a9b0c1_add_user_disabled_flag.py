"""add disabled account flag without changing existing users

Revision ID: d4e7f8a9b0c1
Revises: c3f8a1d2e6b7
Create Date: 2026-11-27 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa


revision = "d4e7f8a9b0c1"
down_revision = "c3f8a1d2e6b7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("is_disabled", sa.Boolean(), nullable=False, server_default=sa.false())
        )


def downgrade() -> None:
    with op.batch_alter_table("users", schema=None) as batch_op:
        batch_op.drop_column("is_disabled")
