from datetime import datetime

from pydantic import BaseModel


class BusStopOut(BaseModel):
    stop_code: str
    road_name: str
    description: str
    latitude: float | None = None
    longitude: float | None = None

    model_config = {"from_attributes": True}


class FavoriteOut(BaseModel):
    stop_code: str
    description: str
    road_name: str
    created_at: datetime

    model_config = {"from_attributes": True}


class FavoriteCreate(BaseModel):
    stop_code: str
