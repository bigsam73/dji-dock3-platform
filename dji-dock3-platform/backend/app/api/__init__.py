from fastapi import APIRouter

from app.api.devices import router as devices_router
from app.api.missions import router as missions_router
from app.api.media import router as media_router
from app.api.livestream import router as livestream_router
from app.api.control import router as control_router
from app.api.webodm import router as webodm_router

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(devices_router)
api_router.include_router(missions_router)
api_router.include_router(media_router)
api_router.include_router(livestream_router)
api_router.include_router(control_router)
api_router.include_router(webodm_router)
