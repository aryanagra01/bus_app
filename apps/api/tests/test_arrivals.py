from datetime import datetime
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_lta_client
from app.main import app
from lta.models import ArrivalResponse, ArrivalStatus, BusArrival, ServiceArrival


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_overrides() -> None:
    yield
    app.dependency_overrides.clear()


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
    mock_lta.get_bus_arrivals.return_value = ArrivalResponse(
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
    app.dependency_overrides[get_lta_client] = lambda: mock_lta

    response = client.get("/api/arrivals/83139")

    assert response.status_code == 200
    body = response.json()
    assert body["stop_code"] == "83139"
    assert body["status"] == "in_service"
    assert body["services"][0]["service_no"] == "15"
    mock_lta.get_bus_arrivals.assert_awaited_once_with(
        stop_code="83139",
        service_no=None,
    )
