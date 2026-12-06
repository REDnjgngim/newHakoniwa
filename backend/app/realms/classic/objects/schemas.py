from app.core.api.schemas import CamelModel
from app.realms.classic.objects.models import ClassicMapObject
from app.realms.classic.reservations.schemas import CoordinateSchema


class MapObjectSchema(CamelModel):
    """マップ上の施設・資源オブジェクト項目。"""

    id: str
    coordinate: CoordinateSchema
    layer_id: int
    object_type: str
    scale: int | None = None
    level: int | None = None

    @classmethod
    def from_model(cls, obj: ClassicMapObject) -> "MapObjectSchema":
        """ORM モデルから API レスポンス用スキーマを生成する。"""
        return cls(
            id=obj.object_id,
            coordinate=CoordinateSchema(x=obj.coord_x, y=obj.coord_y),
            layer_id=obj.layer_id,
            object_type=obj.object_type,
            scale=obj.scale,
            level=obj.level,
        )
