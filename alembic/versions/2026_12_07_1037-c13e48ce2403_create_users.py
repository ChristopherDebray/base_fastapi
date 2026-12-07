"""create users

Revision ID: c13e48ce2403
Revises:
Create Date: 2026-12-07 10:37:22+00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op
from src.core.database import TABLE_PREFIX

revision: str = "c13e48ce2403"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# The prefix comes from the code so that a copy of the base only changes it there,
# before its first deployment.
_TABLE = f"{TABLE_PREFIX}_users"
_UTC_NOW = sa.text("(now() AT TIME ZONE 'utc')")


def upgrade() -> None:
    op.create_table(
        _TABLE,
        sa.Column("issuer", sa.String(255), nullable=False),
        sa.Column("subject", sa.String(255), nullable=False),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("display_name", sa.String(255), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("token_version", sa.Integer(), nullable=False),
        sa.Column("id", sa.String(36), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=_UTC_NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=_UTC_NOW, nullable=False),
        sa.Column("deleted_at", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f(f"pk_{_TABLE}")),
        sa.UniqueConstraint(
            "issuer", "subject", name=op.f(f"uq_{_TABLE}_issuer_subject")
        ),
    )
    op.create_index(op.f(f"ix_{_TABLE}_email"), _TABLE, ["email"])


def downgrade() -> None:
    op.drop_index(op.f(f"ix_{_TABLE}_email"), table_name=_TABLE)
    op.drop_table(_TABLE)
