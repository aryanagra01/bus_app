"""Sync all bus stops from LTA DataMall into Postgres."""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
sys.path.insert(0, str(ROOT / "apps" / "api"))

from app.db import SessionLocal  # noqa: E402

from lta import LTAClient  # noqa: E402
from app.models import BusStop  # noqa: E402


async def fetch_stops() -> list:
    client = LTAClient()
    return await client.fetch_all_bus_stops()


def upsert_stops(records: list) -> int:
    synced_at = datetime.now(timezone.utc)
    db = SessionLocal()
    count = 0
    try:
        for record in records:
            if not record.stop_code:
                continue
            stop = db.get(BusStop, record.stop_code)
            if stop is None:
                stop = BusStop(stop_code=record.stop_code)
                db.add(stop)
            stop.road_name = record.road_name
            stop.description = record.description
            stop.latitude = record.latitude
            stop.longitude = record.longitude
            stop.synced_at = synced_at
            count += 1
        db.commit()
    finally:
        db.close()
    return count


async def main() -> None:
    print("Fetching bus stops from LTA DataMall...")
    records = await fetch_stops()
    print(f"Fetched {len(records)} stops")
    saved = upsert_stops(records)
    print(f"Saved {saved} stops to Postgres")


if __name__ == "__main__":
    asyncio.run(main())
