"""A small LRU + TTL cache for retrieval results.

Retrieval here is deterministic (no sampling, ties broken on `chunk_id`), so a
cached result for a given (mode, query, offset, page size) is byte-identical to
recomputing it. That is what makes caching safe rather than merely fast.

LRU rather than NRU/clock: demo traffic is clustered, not uniform. The same
handful of questions recur while the corpus is stable, so recency is a good
predictor of reuse and the recency bit an NRU variant would maintain carries no
extra information. LRU is also exact and O(1) via `OrderedDict`.

Freshness is handled outside this class: callers key entries on a corpus
fingerprint and call `invalidate()` when it changes, so a newly indexed chunk can
never be screened out by a result computed before it existed.
"""

import time
from collections import OrderedDict
from typing import Any


class SearchCache:
    def __init__(self, capacity: int = 256, ttl_seconds: float = 900.0):
        self.capacity = max(1, capacity)
        self.ttl_seconds = ttl_seconds
        self._entries: OrderedDict[Any, tuple[float, Any]] = OrderedDict()
        self.hits = 0
        self.misses = 0
        self.evictions = 0
        self.invalidations = 0

    def get(self, key: Any) -> Any | None:
        entry = self._entries.get(key)
        if entry is None:
            self.misses += 1
            return None
        stored_at, value = entry
        # A TTL is a backstop only. The corpus fingerprint check is what actually
        # guarantees freshness; this guards against a fingerprint we cannot read.
        if self.ttl_seconds and (time.monotonic() - stored_at) > self.ttl_seconds:
            del self._entries[key]
            self.evictions += 1
            self.misses += 1
            return None
        self._entries.move_to_end(key)
        self.hits += 1
        return value

    def put(self, key: Any, value: Any) -> None:
        if key in self._entries:
            self._entries.move_to_end(key)
        self._entries[key] = (time.monotonic(), value)
        while len(self._entries) > self.capacity:
            self._entries.popitem(last=False)
            self.evictions += 1

    def invalidate(self) -> int:
        """Drop every entry. Called when the corpus fingerprint changes."""
        removed = len(self._entries)
        self._entries.clear()
        self.invalidations += 1
        return removed

    def stats(self) -> dict:
        total = self.hits + self.misses
        return {
            "capacity": self.capacity,
            "ttl_seconds": self.ttl_seconds,
            "size": len(self._entries),
            "hits": self.hits,
            "misses": self.misses,
            "evictions": self.evictions,
            "invalidations": self.invalidations,
            "hit_rate": round(self.hits / total, 4) if total else 0.0,
        }
