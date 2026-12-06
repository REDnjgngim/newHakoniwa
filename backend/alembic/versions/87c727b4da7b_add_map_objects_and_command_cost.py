"""add_map_objects_and_command_cost

Revision ID: 87c727b4da7b
Revises: 0a24a8f0de8b
Create Date: 2026-12-06 14:02:18.878202

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "87c727b4da7b"
down_revision: str | Sequence[str] | None = "0a24a8f0de8b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "classic_map_objects",
        sa.Column("object_id", sa.String(length=64), nullable=False),
        sa.Column("sector_id", sa.Integer(), nullable=False),
        sa.Column("layer_id", sa.Integer(), nullable=False),
        sa.Column("coord_x", sa.Integer(), nullable=False),
        sa.Column("coord_y", sa.Integer(), nullable=False),
        sa.Column("object_type", sa.String(length=32), nullable=False),
        sa.Column("scale", sa.Integer(), nullable=True),
        sa.Column("level", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["sector_id"],
            ["classic_sectors.sector_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("object_id"),
        sa.UniqueConstraint(
            "sector_id",
            "layer_id",
            "coord_x",
            "coord_y",
            name="uq_classic_map_objects_sector_layer_coord",
        ),
    )
    with op.batch_alter_table("classic_command_master") as batch_op:
        batch_op.add_column(
            sa.Column(
                "cost",
                sa.Integer(),
                nullable=False,
                server_default=sa.text("0"),
            )
        )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("classic_command_master") as batch_op:
        batch_op.drop_column("cost")
    op.drop_table("classic_map_objects")
