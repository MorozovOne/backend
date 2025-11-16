import threading
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Dict, Optional


@dataclass
class CacheItem:
    value: Any
    expires_at: datetime


class SimpleTTLCache:
    def __init__(self) -> None:
        self._store: Dict[str, CacheItem] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            item = self._store.get(key)
            if not item:
                return None
            if datetime.utcnow() >= item.expires_at:
                self._store.pop(key, None)
                return None
            return item.value

    def set(self, key: str, value: Any, ttl_seconds: int) -> None:
        expires = datetime.utcnow() + timedelta(seconds=ttl_seconds)
        with self._lock:
            self._store[key] = CacheItem(value=value, expires_at=expires)

    def delete(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()


community_cache = SimpleTTLCache()
user_videos_cache = SimpleTTLCache()
