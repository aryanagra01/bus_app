import uuid
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import get_db
from app.dependencies import get_redis
from app.main import app
from app.models import Base, BusStop, DEFAULT_USER_ID, User


@pytest.fixture
def client(fake_redis) -> TestClient:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSession()
    db.add(User(id=DEFAULT_USER_ID))
    db.add_all(
        [
            BusStop(
                stop_code="83139",
                road_name="Orchard Rd",
                description="Opp Orchard Stn Exit A",
                latitude=1.3,
                longitude=103.83,
            ),
            BusStop(
                stop_code="01012",
                road_name="Victoria St",
                description="Hotel Grand Pacific",
                latitude=1.29,
                longitude=103.85,
            ),
        ]
    )
    db.commit()
    db.close()

    def override_get_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_redis] = lambda: fake_redis
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_search_stops(client: TestClient) -> None:
    response = client.get("/api/stops/search", params={"q": "Orchard"})
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["stop_code"] == "83139"


def test_get_stop(client: TestClient) -> None:
    response = client.get("/api/stops/83139")
    assert response.status_code == 200
    assert response.json()["description"] == "Opp Orchard Stn Exit A"


def test_favorites_flow(client: TestClient) -> None:
    create = client.post("/api/favorites", json={"stop_code": "83139"})
    assert create.status_code == 201

    listed = client.get("/api/favorites")
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    status = client.get("/api/favorites/83139/status")
    assert status.json()["favorited"] is True

    deleted = client.delete("/api/favorites/83139")
    assert deleted.status_code == 204
