from redis.asyncio import Redis

from app.redis_client import get_redis_pool
from lta import LTAClient


def get_lta_client() -> LTAClient:
    return LTAClient()


async def get_redis() -> Redis:
    return await get_redis_pool()
