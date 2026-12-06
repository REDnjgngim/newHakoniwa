from sqlalchemy.orm import Session

from app.realms.classic.masters.cache import get_masters_snapshot
from app.realms.classic.masters.schemas import (
    ClassicMastersResponse,
    CommandMasterSchema,
    LayerMasterSchema,
    TerrainMasterSchema,
)


def get_masters(db: Session) -> ClassicMastersResponse:
    """キャッシュ済みスナップショットからクラシック箱庭のマスタ一覧を返す。"""
    snapshot = get_masters_snapshot(db)
    return ClassicMastersResponse(
        terrains=[
            TerrainMasterSchema(
                terrain_type=terrain.terrain_type,
                name=terrain.name,
            )
            for terrain in snapshot.terrains
        ],
        layers=[
            LayerMasterSchema(
                id=layer.layer_id,
                name=layer.name,
                order=layer.display_order,
                category=layer.category,
            )
            for layer in snapshot.layers
        ],
        commands=[
            CommandMasterSchema(
                command_code=command.command_code,
                name=command.name,
                command_type=command.command_type,
                has_coordinate=command.has_coordinate,
                cost=command.cost,
            )
            for command in snapshot.commands
        ],
    )
