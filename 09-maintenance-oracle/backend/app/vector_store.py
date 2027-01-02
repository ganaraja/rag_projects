"""Qdrant-backed dense retrieval with a deterministic local fallback.

`QdrantVectorStore` is the production-shaped vector index: the same collection
that `backend/pipeline/index_pipeline.py` populates is what search queries. When Qdrant is
unreachable (offline demo, CI, laptop without Docker) `available` is False and
the service silently falls back to in-process cosine similarity over the fixture
corpus, so the MVP never hard-depends on infrastructure.
"""

import logging

from qdrant_client import QdrantClient

from .config import settings
from .embeddings import hash_embed

logger = logging.getLogger(__name__)


class QdrantVectorStore:
    def __init__(self, url: str | None = None, collection: str | None = None):
        self.url = url or settings.qdrant_url
        self.collection = collection or settings.qdrant_collection
        self._client: QdrantClient | None = None
        self._available = False

    def _connect(self) -> QdrantClient | None:
        if self._client is not None:
            return self._client
        if not settings.qdrant_enabled:
            return None
        try:
            client = QdrantClient(url=self.url, timeout=3.0)
            if not client.collection_exists(self.collection):
                logger.warning("Qdrant collection %s does not exist", self.collection)
                return None
            self._client = client
            self._available = True
        except Exception as exc:
            logger.warning("Qdrant unavailable, using local vectors: %s", exc)
            return None
        return self._client

    @property
    def available(self) -> bool:
        return self._connect() is not None

    def search(self, query: str, limit: int = 20) -> list[dict]:
        """Return payload chunks ordered by cosine similarity, best first."""
        client = self._connect()
        if client is None:
            return []
        try:
            response = client.query_points(
                collection_name=self.collection,
                query=hash_embed(query),
                limit=limit,
            )
        except Exception as exc:
            logger.warning("Qdrant query failed, falling back: %s", exc)
            self._available = False
            return []
        results = []
        for point in response.points:
            payload = dict(point.payload or {})
            payload["score"] = round(float(point.score), 6)
            payload["mode"] = "dense"
            results.append(payload)
        # Qdrant does not guarantee an order for equal scores, and hash embeddings
        # produce many exact ties. Sort here so offset paging is stable and a chunk
        # cannot appear on two consecutive pages.
        results.sort(key=lambda item: (-item["score"], item.get("chunk_id", "")))
        return results

    def count(self) -> int:
        client = self._connect()
        if client is None:
            return 0
        try:
            return client.count(self.collection).count
        except Exception:
            return 0
