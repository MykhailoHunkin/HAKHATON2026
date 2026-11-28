"""add password hashes to users

Revision ID: 202611282030
Revises: a4e1c9d2b7f3
"""

from alembic import op
import sqlalchemy as sa


revision = "202611282030"
down_revision = "a4e1c9d2b7f3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("password_hash", sa.String(length=255), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "password_hash")
