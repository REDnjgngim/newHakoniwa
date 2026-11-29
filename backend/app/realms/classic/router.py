from fastapi import APIRouter, Depends

from app.core.api.schemas import COMMON_ERROR_RESPONSES
from app.core.errors import NotFoundError
from app.realms.classic.config import CLASSIC_REALM_ID
from app.realms.classic.masters.router import router as masters_router
from app.realms.classic.periods.router import router as periods_router
from app.realms.classic.reservations.router import router as reservations_router
from app.realms.classic.sectors.router import router as sectors_router


def ensure_classic_realm(realm_id: int) -> None:
    """クラシック箱庭の realm ID であることを検証する。"""
    if realm_id != CLASSIC_REALM_ID:
        raise NotFoundError("指定された realm が見つかりません")


router = APIRouter(
    prefix="/api/realms/{realm_id}",
    tags=["classic"],
    dependencies=[Depends(ensure_classic_realm)],
    responses=COMMON_ERROR_RESPONSES,
)

router.include_router(masters_router)
router.include_router(periods_router)
router.include_router(sectors_router)
router.include_router(reservations_router)
