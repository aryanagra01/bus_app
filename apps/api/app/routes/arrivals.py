from fastapi import APIRouter, Depends, HTTPException, Query
import httpx

from app.dependencies import get_lta_client
from lta import LTAClient
from lta.models import ArrivalResponse

router = APIRouter(tags=["arrivals"])


@router.get("/arrivals/{stop_code}", response_model=ArrivalResponse)
async def get_arrivals(
    stop_code: str,
    service: str | None = Query(default=None, description="Optional bus service number"),
    client: LTAClient = Depends(get_lta_client),
) -> ArrivalResponse:
    if not stop_code.isdigit() or len(stop_code) != 5:
        raise HTTPException(status_code=400, detail="Stop code must be a 5-digit number")

    try:
        return await client.get_bus_arrivals(stop_code=stop_code, service_no=service)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except httpx.HTTPStatusError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"LTA API error: {exc.response.status_code}",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail="Could not reach LTA API") from exc
