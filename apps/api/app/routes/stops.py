from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import BusStopOut
from app.services import stops as stop_service

router = APIRouter(tags=["stops"])


@router.get("/stops/search", response_model=list[BusStopOut])
def search_stops(
    q: str = Query(min_length=1, description="Search by stop code, name, or road"),
    db: Session = Depends(get_db),
) -> list[BusStopOut]:
    return stop_service.search_bus_stops(db, q)


@router.get("/stops/{stop_code}", response_model=BusStopOut)
def get_stop(stop_code: str, db: Session = Depends(get_db)) -> BusStopOut:
    if not stop_code.isdigit() or len(stop_code) != 5:
        raise HTTPException(status_code=400, detail="Stop code must be a 5-digit number")

    stop = stop_service.get_bus_stop(db, stop_code)
    if stop is None:
        raise HTTPException(status_code=404, detail="Stop not found")
    return stop
