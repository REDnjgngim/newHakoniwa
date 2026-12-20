"""add_id_to_classic_logs

Revision ID: 9c4f2a7b1d3e
Revises: 1eea2db799ce
Create Date: 2026-12-19 23:25:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "9c4f2a7b1d3e"
down_revision: str | Sequence[str] | None = "1eea2db799ce"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "_classic_logs_new",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("sector_id", sa.Integer(), nullable=False),
        sa.Column("global_turn", sa.Integer(), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("type", sa.String(length=64), nullable=False),
        sa.Column("action_id", sa.Integer(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("visibility", sa.String(length=16), nullable=False),
        sa.Column("metadata", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["sector_id"],
            ["classic_sectors.sector_id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "sector_id",
            "global_turn",
            "seq",
            name="uq_classic_logs_sector_turn_seq",
        ),
    )
    op.execute(
        sa.text(
            "WITH action_order AS ("
            "    SELECT"
            "        sector_id,"
            "        global_turn,"
            "        action_id,"
            "        ROW_NUMBER() OVER ("
            "            PARTITION BY sector_id, global_turn"
            "            ORDER BY MIN(seq) ASC, action_id ASC"
            "        ) AS new_action_id"
            "    FROM classic_logs"
            "    GROUP BY sector_id, global_turn, action_id"
            ") "
            "INSERT INTO _classic_logs_new "
            "(sector_id, global_turn, seq, type, action_id, text, visibility, "
            "metadata, created_at) "
            "SELECT"
            "    l.sector_id,"
            "    l.global_turn,"
            "    l.seq,"
            "    l.type,"
            "    a.new_action_id,"
            "    l.text,"
            "    l.visibility,"
            "    l.metadata,"
            "    l.created_at "
            "FROM classic_logs AS l "
            "JOIN action_order AS a "
            "  ON l.sector_id = a.sector_id "
            " AND l.global_turn = a.global_turn "
            " AND l.action_id = a.action_id "
            "ORDER BY l.global_turn ASC, l.sector_id ASC, l.seq ASC"
        )
    )
    op.drop_index("ix_classic_logs_sector_action", table_name="classic_logs")
    op.drop_index("ix_classic_logs_sector_turn_type", table_name="classic_logs")
    op.drop_table("classic_logs")
    op.rename_table("_classic_logs_new", "classic_logs")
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
    op.create_table(
        "_classic_logs_old",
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
    op.execute(
        sa.text(
            "INSERT INTO _classic_logs_old "
            "(sector_id, global_turn, seq, type, action_id, text, visibility, "
            "metadata, created_at) "
            "SELECT sector_id, global_turn, seq, type, CAST(action_id AS TEXT), text, "
            "visibility, metadata, created_at "
            "FROM classic_logs "
            "ORDER BY id ASC"
        )
    )
    op.drop_index("ix_classic_logs_sector_action", table_name="classic_logs")
    op.drop_index("ix_classic_logs_sector_turn_type", table_name="classic_logs")
    op.drop_table("classic_logs")
    op.rename_table("_classic_logs_old", "classic_logs")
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
