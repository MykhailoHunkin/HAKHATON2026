"""widen learner_profiles.help_style to 255

LLM возвращает не одно слово, а фразу вида «просит объяснение и пошаговый
разбор; задаёт прямые вопросы». В String(64) это не влезает: MySQL падает с
1406 Data too long, а SQLite молча обрезает, поэтому баг был не виден на тестах.

Revision ID: a4e1c9d2b7f3
Revises: 08caf1866cfe
Create Date: 2026-11-28 15:42:10.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a4e1c9d2b7f3"
down_revision: str | None = "08caf1866cfe"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("learner_profiles") as batch:
        batch.alter_column(
            "help_style",
            existing_type=sa.String(length=64),
            type_=sa.String(length=255),
            existing_nullable=True,
        )


def downgrade() -> None:
    with op.batch_alter_table("learner_profiles") as batch:
        batch.alter_column(
            "help_style",
            existing_type=sa.String(length=255),
            type_=sa.String(length=64),
            existing_nullable=True,
        )
