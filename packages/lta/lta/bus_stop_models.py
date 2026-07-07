from pydantic import BaseModel


class BusStopRecord(BaseModel):
    stop_code: str
    road_name: str
    description: str
    latitude: float
    longitude: float


class BusStopSearchResult(BaseModel):
    stop_code: str
    road_name: str
    description: str
    latitude: float | None = None
    longitude: float | None = None
