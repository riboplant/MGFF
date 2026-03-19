import hashlib
import json
from cachetools import TTLCache

_cache: TTLCache = TTLCache(maxsize=256, ttl=300)  # 5 minutes


def cache_key(*args, **kwargs) -> str:
    data = json.dumps({"args": args, "kwargs": kwargs}, sort_keys=True)
    return hashlib.md5(data.encode()).hexdigest()


def get(key: str):
    return _cache.get(key)


def set(key: str, value) -> None:
    _cache[key] = value


def clear() -> None:
    _cache.clear()
