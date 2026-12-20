"""create_classic_logs

Revision ID: 1eea2db799ce
Revises: 87c727b4da7b
Create Date: 2026-12-19 22:38:13.633012

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "1eea2db799ce"
down_revision: str | Sequence[str] | None = "87c727b4da7b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "classic_logs",
        sa.Column("sector_id", sa.Integer(), nullable=False),
        sa.Column("global_turn", sa.Integer(), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("type", sa.String(length=64), nullable=False),
        sa.Column("action_id", sa.String(length=64), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("visibility", sa.String(length=16), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["sector_id"],
            ["classic_sectors.sector_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("sector_id", "global_turn", "seq"),
    )
    op.create_index(
        "ix_classic_logs_sector_turn_type",
        "classic_logs",
        ["sector_id", "global_turn", "type"],
        unique=False,
    )
    op.create_index(
        "ix_classic_logs_sector_action",
        "classic_logs",
        ["sector_id", "action_id"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_classic_logs_sector_action", table_name="classic_logs")
    op.drop_index("ix_classic_logs_sector_turn_type", table_name="classic_logs")
    op.drop_table("classic_logs")
