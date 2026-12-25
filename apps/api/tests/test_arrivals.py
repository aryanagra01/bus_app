from datetime import datetime
from unittest.mock import AsyncMock

import httpx
import anyio
import pytest
import fakeredis.aioredis
from fastapi.testclient import TestClient

from app.dependencies import get_lta_client, get_redis
from app.main import app
from lta.models import ArrivalResponse, ArrivalStatus, BusArrival, ServiceArrival


@pytest.fixture
def client(fake_redis: fakeredis.aioredis.FakeRedis) -> TestClient:
    app.dependency_overrides[get_redis] = lambda: fake_redis
    yield TestClient(app)
    app.dependency_overrides.clear()


def _sample_arrival_response() -> ArrivalResponse:
    return ArrivalResponse(
        stop_code="83139",
        fetched_at=datetime.fromisoformat("2026-07-03T10:00:00+08:00"),
        status=ArrivalStatus.IN_SERVICE,
        services=[
            ServiceArrival(
                service_no="15",
                operator="GAS",
                buses=[
                    BusArrival(
                        estimated_arrival=datetime.fromisoformat(
                            "2026-07-03T10:05:00+08:00"
                        ),
                        minutes_away=5,
                        load="SEA",
                        wheelchair_accessible=True,
                        type="SD",
                        monitored=True,
                    )
                ],
            )
        ],
    )


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_invalid_stop_code(client: TestClient) -> None:
    response = client.get("/api/arrivals/123")
    assert response.status_code == 400
    assert response.json()["detail"] == "Stop code must be a 5-digit number"


def test_arrivals_returns_normalized_payload(client: TestClient) -> None:
    mock_lta = AsyncMock()
    mock_lta.get_bus_arrivals.return_value = _sample_arrival_response()
    app.dependency_overrides[get_lta_client] = lambda: mock_lta

    response = client.get("/api/arrivals/83139")

    assert response.status_code == 200
    body = response.json()
    assert body["stop_code"] == "83139"
    assert body["status"] == "in_service"
    assert body["cache_hit"] is False
    assert body["services"][0]["service_no"] == "15"
    mock_lta.get_bus_arrivals.assert_awaited_once_with(
        stop_code="83139",
        service_no=None,
    )


def test_arrivals_cache_hit(client: TestClient) -> None:
    mock_lta = AsyncMock()
    mock_lta.get_bus_arrivals.return_value = _sample_arrival_response()
    app.dependency_overrides[get_lta_client] = lambda: mock_lta

    first = client.get("/api/arrivals/83139")
    second = client.get("/api/arrivals/83139")

    assert first.status_code == 200
    assert first.json()["cache_hit"] is False
    assert second.status_code == 200
    assert second.json()["cache_hit"] is True
    mock_lta.get_bus_arrivals.assert_awaited_once()


def test_arrivals_tracks_active_stop(
    client: TestClient, fake_redis: fakeredis.aioredis.FakeRedis
) -> None:
    mock_lta = AsyncMock()
    mock_lta.get_bus_arrivals.return_value = _sample_arrival_response()
    app.dependency_overrides[get_lta_client] = lambda: mock_lta

    client.get("/api/arrivals/83139")

    async def check() -> None:
        members = await fake_redis.smembers("active_stops")
        assert members == {"83139"}

    anyio.run(check)


def test_arrivals_stale_fallback(
    client: TestClient, fake_redis: fakeredis.aioredis.FakeRedis
) -> None:
    mock_lta = AsyncMock()
    mock_lta.get_bus_arrivals.return_value = _sample_arrival_response()
    app.dependency_overrides[get_lta_client] = lambda: mock_lta

    client.get("/api/arrivals/83139")

    async def clear_fresh() -> None:
        await fake_redis.delete("arrivals:83139")

    anyio.run(clear_fresh)

    mock_lta.get_bus_arrivals.side_effect = httpx.RequestError(
        "connection failed", request=httpx.Request("GET", "http://test")
    )

    response = client.get("/api/arrivals/83139")

    assert response.status_code == 200
    body = response.json()
    assert body["cache_hit"] is False
    assert body["status"] == "lta_unavailable"


def test_arrivals_lta_down_no_stale_returns_503(client: TestClient) -> None:
    mock_lta = AsyncMock()
    mock_lta.get_bus_arrivals.side_effect = httpx.RequestError(
        "connection failed", request=httpx.Request("GET", "http://test")
    )
    app.dependency_overrides[get_lta_client] = lambda: mock_lta

    response = client.get("/api/arrivals/83139")

    assert response.status_code == 503
    assert response.json()["detail"] == "LTA API unavailable and no cached data"
