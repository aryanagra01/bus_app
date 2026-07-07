from fastapi import APIRouter

from app.routes import arrivals, favorites, stops

router = APIRouter()
router.include_router(arrivals.router)
router.include_router(stops.router)
router.include_router(favorites.router)
