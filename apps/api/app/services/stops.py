from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.models import BusStop, Favorite, DEFAULT_USER_ID


def search_bus_stops(db: Session, query: str, limit: int = 20) -> list[BusStop]:
    term = query.strip()
    if not term:
        return []

    pattern = f"%{term}%"
    return (
        db.query(BusStop)
        .filter(
            or_(
                BusStop.stop_code.ilike(pattern),
                BusStop.description.ilike(pattern),
                BusStop.road_name.ilike(pattern),
            )
        )
        .order_by(BusStop.description)
        .limit(limit)
        .all()
    )


def get_bus_stop(db: Session, stop_code: str) -> BusStop | None:
    return db.get(BusStop, stop_code)


def list_favorites(db: Session, user_id=DEFAULT_USER_ID) -> list[Favorite]:
    return (
        db.query(Favorite)
        .options(joinedload(Favorite.stop))
        .filter(Favorite.user_id == user_id)
        .order_by(Favorite.created_at.desc())
        .all()
    )


def add_favorite(db: Session, stop_code: str, user_id=DEFAULT_USER_ID) -> Favorite:
    stop = db.get(BusStop, stop_code)
    if stop is None:
        raise ValueError("Stop not found")

    existing = (
        db.query(Favorite)
        .filter(Favorite.user_id == user_id, Favorite.stop_code == stop_code)
        .first()
    )
    if existing:
        return (
            db.query(Favorite)
            .options(joinedload(Favorite.stop))
            .filter(Favorite.user_id == user_id, Favorite.stop_code == stop_code)
            .one()
        )

    favorite = Favorite(user_id=user_id, stop_code=stop_code)
    db.add(favorite)
    db.commit()
    favorite = (
        db.query(Favorite)
        .options(joinedload(Favorite.stop))
        .filter(Favorite.user_id == user_id, Favorite.stop_code == stop_code)
        .one()
    )
    return favorite


def remove_favorite(db: Session, stop_code: str, user_id=DEFAULT_USER_ID) -> bool:
    favorite = (
        db.query(Favorite)
        .filter(Favorite.user_id == user_id, Favorite.stop_code == stop_code)
        .first()
    )
    if favorite is None:
        return False
    db.delete(favorite)
    db.commit()
    return True


def is_favorited(db: Session, stop_code: str, user_id=DEFAULT_USER_ID) -> bool:
    return (
        db.query(Favorite)
        .filter(Favorite.user_id == user_id, Favorite.stop_code == stop_code)
        .first()
        is not None
    )
