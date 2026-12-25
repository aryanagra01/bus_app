import os

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", "30"))
STALE_CACHE_TTL_SECONDS = int(os.getenv("STALE_CACHE_TTL_SECONDS", "3600"))
