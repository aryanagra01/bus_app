from redis.asyncio import Redis

from app.config import REDIS_URL

_redis: Redis | None = None


async def get_redis_pool() -> Redis:
    global _redis
    if _redis is None:
        _redis = Redis.from_url(REDIS_URL, decode_responses=True)
    return _redis


async def close_redis() -> None:
    global _redis
    if _redis is not None:
        await _redis.aclose()
        _redis = None


async def ping_redis() -> bool:
    redis = await get_redis_pool()
    return await redis.ping()
