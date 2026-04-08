import logging

from app.config import settings

logger = logging.getLogger(__name__)

try:
    import redis
    redis_client = redis.from_url(settings.redis_url, decode_responses=True)
    redis_client.ping()
    logger.info("Connected to Redis")
except Exception:
    logger.warning("Redis unavailable — using in-memory fallback (dev only)")

    class _InMemoryRedis:
        """Minimal Redis-like interface for development without Redis."""

        def __init__(self):
            self._store: dict[str, str] = {}

        def get(self, key: str) -> str | None:
            return self._store.get(key)

        def setex(self, key: str, ttl: int, value: str) -> bool:
            self._store[key] = value
            return True

        def delete(self, key: str) -> int:
            return 1 if self._store.pop(key, None) is not None else 0

        def ping(self) -> bool:
            return True

    redis_client = _InMemoryRedis()
