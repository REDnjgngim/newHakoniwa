from fastapi import APIRouter

from app.core.api.dependencies import DbSession
from app.realms.classic.masters import service
from app.realms.classic.masters.schemas import ClassicMastersResponse

router = APIRouter()


@router.get(
    "/masters",
    response_model=ClassicMastersResponse,
    response_model_exclude_none=True,
)
def get_classic_masters(
    realm_id: int,
    db: DbSession,
) -> ClassicMastersResponse:
    """クラシック箱庭の地形・レイヤー・コマンドマスタ一覧を返却する。"""
    _ = realm_id
    return service.get_masters(db)
