"""change_object_id_to_int

Revision ID: b7e3d1a4c8f2
Revises: 9c4f2a7b1d3e
Create Date: 2026-12-19 23:55:00.000000

"""

import json
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b7e3d1a4c8f2"
down_revision: str | Sequence[str] | None = "9c4f2a7b1d3e"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("classic_periods") as batch_op:
        batch_op.add_column(
            sa.Column(
                "next_object_id",
                sa.Integer(),
                nullable=False,
                server_default=sa.text("1"),
            )
        )

    op.create_table(
        "_classic_map_objects_new",
        sa.Column("object_id", sa.Integer(), autoincrement=False, nullable=False),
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

    conn = op.get_bind()
    old_to_new: dict[str, int] = {}
    next_id = 1

    old_objects = conn.execute(
        sa.text(
            "SELECT object_id, sector_id, layer_id, coord_x, coord_y, object_type, scale, level "
            "FROM classic_map_objects "
            "ORDER BY sector_id ASC, layer_id ASC, coord_y ASC, coord_x ASC, object_id ASC"
        )
    ).mappings()
    for row in old_objects:
        old_id = str(row["object_id"])
        new_id = next_id
        next_id += 1
        old_to_new[old_id] = new_id
        conn.execute(
            sa.text(
                "INSERT INTO _classic_map_objects_new "
                "(object_id, sector_id, layer_id, coord_x, coord_y, object_type, scale, level) "
                "VALUES (:object_id, :sector_id, :layer_id, :coord_x, :coord_y, "
                ":object_type, :scale, :level)"
            ),
            {
                "object_id": new_id,
                "sector_id": row["sector_id"],
                "layer_id": row["layer_id"],
                "coord_x": row["coord_x"],
                "coord_y": row["coord_y"],
                "object_type": row["object_type"],
                "scale": row["scale"],
                "level": row["level"],
            },
        )

    log_rows = conn.execute(sa.text("SELECT id, metadata FROM classic_logs")).mappings()
    for log_row in log_rows:
        raw_meta = log_row["metadata"]
        meta = json.loads(raw_meta) if isinstance(raw_meta, str) else dict(raw_meta)
        if not isinstance(meta, dict):
            continue
        raw_object_id = meta.get("object_id")
        if isinstance(raw_object_id, str):
            mapped_id = old_to_new.get(raw_object_id)
            if mapped_id is None:
                mapped_id = next_id
                next_id += 1
                old_to_new[raw_object_id] = mapped_id
            meta["object_id"] = mapped_id
            conn.execute(
                sa.text("UPDATE classic_logs SET metadata = :metadata WHERE id = :id"),
                {
                    "id": log_row["id"],
                    "metadata": json.dumps(meta, ensure_ascii=False),
                },
            )

    conn.execute(
        sa.text("UPDATE classic_periods SET next_object_id = :next_id"),
        {"next_id": next_id},
    )

    op.drop_table("classic_map_objects")
    op.rename_table("_classic_map_objects_new", "classic_map_objects")


def downgrade() -> None:
    """Downgrade schema."""
    op.create_table(
        "_classic_map_objects_old",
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
    op.execute(
        sa.text(
            "INSERT INTO _classic_map_objects_old "
            "(object_id, sector_id, layer_id, coord_x, coord_y, object_type, scale, level) "
            "SELECT CAST(object_id AS TEXT), sector_id, layer_id, coord_x, coord_y, "
            "object_type, scale, level "
            "FROM classic_map_objects "
            "ORDER BY object_id ASC"
        )
    )
    op.drop_table("classic_map_objects")
    op.rename_table("_classic_map_objects_old", "classic_map_objects")

    with op.batch_alter_table("classic_periods") as batch_op:
        batch_op.drop_column("next_object_id")
