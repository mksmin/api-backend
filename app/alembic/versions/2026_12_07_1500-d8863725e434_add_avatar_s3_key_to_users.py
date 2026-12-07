"""add avatar s3 key to users

Revision ID: d8863725e434
Revises: d8f19bfb2a60
Create Date: 2026-12-07 15:00:46.318498

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d8863725e434"
down_revision: str | None = "d8f19bfb2a60"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "users",
        sa.Column(
            "avatar_s3_key",
            sa.Text(),
            nullable=True,
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column(
        "users",
        "avatar_s3_key",
    )
