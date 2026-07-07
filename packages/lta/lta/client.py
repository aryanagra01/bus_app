from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import httpx

from lta.models import ArrivalResponse, ArrivalStatus, BusArrival, ServiceArrival
from lta.settings import settings
from lta.bus_stop_models import BusStopRecord


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)


def _minutes_away(estimated: datetime | None, now: datetime) -> int | None:
    if estimated is None:
        return None
    delta = estimated - now
    return max(0, int(delta.total_seconds() // 60))


def _normalize_bus(raw: dict[str, Any], now: datetime) -> BusArrival | None:
    estimated = _parse_datetime(raw.get("EstimatedArrival"))
    if estimated is None:
        return None

    return BusArrival(
        estimated_arrival=estimated,
        minutes_away=_minutes_away(estimated, now),
        load=raw.get("Load") or None,
        wheelchair_accessible=raw.get("Feature") == "WAB",
        type=raw.get("Type") or None,
        monitored=str(raw.get("Monitored")) == "1",
    )


def normalize_arrivals(
    stop_code: str,
    payload: dict[str, Any] | None,
    fetched_at: datetime | None = None,
) -> ArrivalResponse:
    now = fetched_at or datetime.now(timezone.utc).astimezone()

    if not payload:
        return ArrivalResponse(
            stop_code=stop_code,
            fetched_at=now,
            status=ArrivalStatus.NO_BUSES,
            services=[],
        )

    services: list[ServiceArrival] = []
    for item in payload.get("Services", []):
        buses: list[BusArrival] = []
        for key in ("NextBus", "NextBus2", "NextBus3"):
            raw_bus = item.get(key) or {}
            bus = _normalize_bus(raw_bus, now)
            if bus is not None:
                buses.append(bus)

        services.append(
            ServiceArrival(
                service_no=str(item.get("ServiceNo", "")),
                operator=str(item.get("Operator", "")),
                buses=buses,
            )
        )

    status = ArrivalStatus.IN_SERVICE if services else ArrivalStatus.NO_BUSES
    return ArrivalResponse(
        stop_code=str(payload.get("BusStopCode", stop_code)),
        fetched_at=now,
        status=status,
        services=services,
    )


class LTAClient:
    def __init__(
        self,
        account_key: str | None = None,
        base_url: str | None = None,
        timeout_seconds: float | None = None,
    ) -> None:
        self.account_key = account_key or settings.lta_account_key
        self.base_url = (base_url or settings.lta_base_url).rstrip("/")
        self.timeout_seconds = timeout_seconds or settings.lta_timeout_seconds

    async def get_bus_arrivals(
        self,
        stop_code: str,
        service_no: str | None = None,
    ) -> ArrivalResponse:
        if not self.account_key:
            raise ValueError("LTA_ACCOUNT_KEY is not set")

        params: dict[str, str] = {"BusStopCode": stop_code}
        if service_no:
            params["ServiceNo"] = service_no

        headers = {"AccountKey": self.account_key, "Accept": "application/json"}
        url = f"{self.base_url}/v3/BusArrival"

        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.get(url, params=params, headers=headers)

        if response.status_code != 200:
            raise httpx.HTTPStatusError(
                f"LTA API returned {response.status_code}",
                request=response.request,
                response=response,
            )

        if not response.content:
            return ArrivalResponse(
                stop_code=stop_code,
                fetched_at=datetime.now(timezone.utc).astimezone(),
                status=ArrivalStatus.NO_BUSES,
                services=[],
            )

        payload = response.json()
        return normalize_arrivals(stop_code, payload)

    async def fetch_bus_stops_page(self, skip: int = 0) -> list[BusStopRecord]:
        if not self.account_key:
            raise ValueError("LTA_ACCOUNT_KEY is not set")

        headers = {"AccountKey": self.account_key, "Accept": "application/json"}
        url = f"{self.base_url}/BusStops"
        params = {"$skip": str(skip)} if skip else None

        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.get(url, params=params, headers=headers)

        if response.status_code != 200:
            raise httpx.HTTPStatusError(
                f"LTA API returned {response.status_code}",
                request=response.request,
                response=response,
            )

        payload = response.json()
        records: list[BusStopRecord] = []
        for item in payload.get("value", []):
            records.append(
                BusStopRecord(
                    stop_code=str(item.get("BusStopCode", "")),
                    road_name=str(item.get("RoadName", "")),
                    description=str(item.get("Description", "")),
                    latitude=float(item.get("Latitude", 0)),
                    longitude=float(item.get("Longitude", 0)),
                )
            )
        return records

    async def fetch_all_bus_stops(self) -> list[BusStopRecord]:
        all_stops: list[BusStopRecord] = []
        skip = 0
        while True:
            page = await self.fetch_bus_stops_page(skip=skip)
            if not page:
                break
            all_stops.extend(page)
            if len(page) < 500:
                break
            skip += 500
        return all_stops
