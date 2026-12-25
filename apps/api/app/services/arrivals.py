import logging

import httpx
from redis.asyncio import Redis

from app.config import CACHE_TTL_SECONDS, STALE_CACHE_TTL_SECONDS
from lta import LTAClient
from lta.models import ArrivalResponse, ArrivalStatus

logger = logging.getLogger(__name__)

ACTIVE_STOPS_KEY = "active_stops"


def _cache_key(stop_code: str, service_no: str | None) -> str:
    if service_no:
        return f"arrivals:{stop_code}:{service_no}"
    return f"arrivals:{stop_code}"


def _stale_cache_key(stop_code: str, service_no: str | None) -> str:
    if service_no:
        return f"arrivals:stale:{stop_code}:{service_no}"
    return f"arrivals:stale:{stop_code}"


async def track_active_stop(redis: Redis, stop_code: str) -> None:
    await redis.sadd(ACTIVE_STOPS_KEY, stop_code)


async def get_cached_arrivals(
    redis: Redis, stop_code: str, service_no: str | None
) -> ArrivalResponse | None:
    data = await redis.get(_cache_key(stop_code, service_no))
    if data is None:
        return None
    response = ArrivalResponse.model_validate_json(data)
    response.cache_hit = True
    return response


async def store_arrivals(
    redis: Redis,
    response: ArrivalResponse,
    service_no: str | None,
    ttl: int = CACHE_TTL_SECONDS,
    stale_ttl: int = STALE_CACHE_TTL_SECONDS,
) -> None:
    payload = response.model_dump_json()
    key = _cache_key(response.stop_code, service_no)
    stale_key = _stale_cache_key(response.stop_code, service_no)
    await redis.set(key, payload, ex=ttl)
    await redis.set(stale_key, payload, ex=stale_ttl)


async def get_stale_arrivals(
    redis: Redis, stop_code: str, service_no: str | None
) -> ArrivalResponse | None:
    data = await redis.get(_stale_cache_key(stop_code, service_no))
    if data is None:
        return None
    response = ArrivalResponse.model_validate_json(data)
    response.cache_hit = False
    response.status = ArrivalStatus.LTA_UNAVAILABLE
    return response


class LTAUnavailableError(Exception):
    pass


async def fetch_arrivals_with_cache(
    redis: Redis,
    lta_client: LTAClient,
    stop_code: str,
    service_no: str | None,
    cache_ttl: int = CACHE_TTL_SECONDS,
) -> ArrivalResponse:
    await track_active_stop(redis, stop_code)

    cached = await get_cached_arrivals(redis, stop_code, service_no)
    if cached is not None:
        logger.info("cache hit stop_code=%s service=%s", stop_code, service_no)
        return cached

    logger.info("cache miss stop_code=%s service=%s", stop_code, service_no)

    try:
        response = await lta_client.get_bus_arrivals(
            stop_code=stop_code, service_no=service_no
        )
        response.cache_hit = False
        await store_arrivals(redis, response, service_no, ttl=cache_ttl)
        return response
    except (httpx.HTTPStatusError, httpx.RequestError, ValueError) as exc:
        logger.warning("LTA fetch failed stop_code=%s: %s", stop_code, exc)
        stale = await get_stale_arrivals(redis, stop_code, service_no)
        if stale is not None:
            logger.info("serving stale cache stop_code=%s", stop_code)
            return stale
        raise LTAUnavailableError(str(exc)) from exc
