from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import FavoriteCreate, FavoriteOut
from app.services import stops as stop_service

router = APIRouter(tags=["favorites"])


def _favorite_out(favorite) -> FavoriteOut:
    return FavoriteOut(
        stop_code=favorite.stop_code,
        description=favorite.stop.description,
        road_name=favorite.stop.road_name,
        created_at=favorite.created_at,
    )


@router.get("/favorites", response_model=list[FavoriteOut])
def list_favorites(db: Session = Depends(get_db)) -> list[FavoriteOut]:
    favorites = stop_service.list_favorites(db)
    return [_favorite_out(favorite) for favorite in favorites]


@router.get("/favorites/{stop_code}/status")
def favorite_status(stop_code: str, db: Session = Depends(get_db)) -> dict[str, bool]:
    if not stop_code.isdigit() or len(stop_code) != 5:
        raise HTTPException(status_code=400, detail="Stop code must be a 5-digit number")
    return {"favorited": stop_service.is_favorited(db, stop_code)}


@router.post("/favorites", response_model=FavoriteOut, status_code=201)
def create_favorite(
    body: FavoriteCreate,
    db: Session = Depends(get_db),
) -> FavoriteOut:
    if not body.stop_code.isdigit() or len(body.stop_code) != 5:
        raise HTTPException(status_code=400, detail="Stop code must be a 5-digit number")

    try:
        favorite = stop_service.add_favorite(db, body.stop_code)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return _favorite_out(favorite)


@router.delete("/favorites/{stop_code}", status_code=204)
def delete_favorite(stop_code: str, db: Session = Depends(get_db)) -> None:
    if not stop_code.isdigit() or len(stop_code) != 5:
        raise HTTPException(status_code=400, detail="Stop code must be a 5-digit number")

    removed = stop_service.remove_favorite(db, stop_code)
    if not removed:
        raise HTTPException(status_code=404, detail="Favorite not found")
