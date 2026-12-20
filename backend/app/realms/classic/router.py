from fastapi import APIRouter

from app.core.api.schemas import COMMON_ERROR_RESPONSES
from app.realms.classic.config import CLASSIC_REALM_ID
from app.realms.classic.logs.router import router as logs_router
from app.realms.classic.masters.router import router as masters_router
from app.realms.classic.periods.router import router as periods_router
from app.realms.classic.reservations.router import router as reservations_router
from app.realms.classic.sectors.router import router as sectors_router

router = APIRouter(
    prefix=f"/api/realms/{CLASSIC_REALM_ID}",
    tags=["classic"],
    responses=COMMON_ERROR_RESPONSES,
)

router.include_router(masters_router)
router.include_router(periods_router)
router.include_router(sectors_router)
router.include_router(reservations_router)
router.include_router(logs_router)
