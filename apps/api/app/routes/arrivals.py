from fastapi import APIRouter, Depends, HTTPException, Query
from redis.asyncio import Redis

from app.dependencies import get_lta_client, get_redis
from app.services.arrivals import LTAUnavailableError, fetch_arrivals_with_cache
from lta import LTAClient
from lta.models import ArrivalResponse

router = APIRouter(tags=["arrivals"])


@router.get("/arrivals/{stop_code}", response_model=ArrivalResponse)
async def get_arrivals(
    stop_code: str,
    service: str | None = Query(default=None, description="Optional bus service number"),
    client: LTAClient = Depends(get_lta_client),
    redis: Redis = Depends(get_redis),
) -> ArrivalResponse:
    if not stop_code.isdigit() or len(stop_code) != 5:
        raise HTTPException(status_code=400, detail="Stop code must be a 5-digit number")

    try:
        return await fetch_arrivals_with_cache(
            redis=redis,
            lta_client=client,
            stop_code=stop_code,
            service_no=service,
        )
    except LTAUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail="LTA API unavailable and no cached data",
        ) from exc
