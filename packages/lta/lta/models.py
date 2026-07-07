from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class ArrivalStatus(str, Enum):
    IN_SERVICE = "in_service"
    NO_BUSES = "no_buses"
    LTA_UNAVAILABLE = "lta_unavailable"


class BusArrival(BaseModel):
    estimated_arrival: datetime | None = None
    minutes_away: int | None = None
    load: str | None = None
    wheelchair_accessible: bool = False
    type: str | None = None
    monitored: bool = False


class ServiceArrival(BaseModel):
    service_no: str
    operator: str
    buses: list[BusArrival] = Field(default_factory=list)


class ArrivalResponse(BaseModel):
    stop_code: str
    fetched_at: datetime
    cache_hit: bool = False
    status: ArrivalStatus
    services: list[ServiceArrival] = Field(default_factory=list)
