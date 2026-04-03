import json
import logging
import threading
import time
from collections.abc import Callable

from app.core.config import Settings

logger = logging.getLogger("resume_matcher.cache")

try:
    import redis
except ImportError:  # pragma: no cover - dependency present in production requirements
    redis = None


class CacheBackend:
    def get(self, key: str) -> dict | None:
        raise NotImplementedError

    def set(self, key: str, value: dict, ttl_seconds: int) -> None:
        raise NotImplementedError


class InMemoryCacheBackend(CacheBackend):
    def __init__(self):
        self._values: dict[str, tuple[float, dict]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> dict | None:
        with self._lock:
            entry = self._values.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if expires_at < time.time():
                self._values.pop(key, None)
                return None
            return value

    def set(self, key: str, value: dict, ttl_seconds: int) -> None:
        with self._lock:
            self._values[key] = (time.time() + ttl_seconds, value)


class RedisCacheBackend(CacheBackend):
    def __init__(self, redis_url: str):
        if redis is None:
            raise RuntimeError("redis dependency is not installed")
        self._client = redis.from_url(redis_url, decode_responses=True)

    def get(self, key: str) -> dict | None:
        payload = self._client.get(key)
        if payload is None:
            return None
        return json.loads(payload)

    def set(self, key: str, value: dict, ttl_seconds: int) -> None:
        self._client.setex(key, ttl_seconds, json.dumps(value))


def build_cache_backend(settings: Settings) -> CacheBackend:
    if settings.cache_enabled and settings.redis_url:
        try:
            logger.info("Using Redis cache backend.")
            return RedisCacheBackend(settings.redis_url)
        except Exception as exc:  # pragma: no cover - fallback safety path
            logger.warning("Falling back to in-memory cache: %s", exc)

    logger.info("Using in-memory cache backend.")
    return InMemoryCacheBackend()


def cache_key_for(*parts: str) -> str:
    return "::".join(part.strip().lower() for part in parts)

