from app.fixture_store import load_fixture_chunks
from app.rag import RevenueCompassService
from app.vector_store import QdrantVectorStore


class FakeVectorStore:
    """Stands in for a live Qdrant collection."""

    def __init__(self, payloads):
        self.payloads = payloads
        self.calls = 0

    def search(self, query, limit=20):
        self.calls += 1
        return [
            {**payload, "score": 0.99 - index * 0.01, "mode": "dense"}
            for index, payload in enumerate(self.payloads[:limit])
        ]


def test_dense_search_prefers_vector_store_when_available():
    chunks = load_fixture_chunks()
    fake = FakeVectorStore(chunks[:3])
    service = RevenueCompassService(chunks, vector_store=fake)

    results = service.corpus.dense_search("gross revenue churn definition cancellations downgrades", 10)

    assert fake.calls == 1
    assert len(results) == 3
    assert all(result["mode"] == "dense" for result in results)


def test_dense_search_falls_back_when_vector_store_returns_nothing():
    chunks = load_fixture_chunks()
    fake = FakeVectorStore([])
    service = RevenueCompassService(chunks, vector_store=fake)

    results = service.corpus.dense_search("gross revenue churn definition cancellations downgrades", 5)

    # Store was consulted, then the deterministic local vectors answered.
    assert fake.calls == 1
    assert len(results) == 5
    assert results[0]["chunk_id"]


def test_hybrid_and_reranked_work_with_vector_store():
    chunks = load_fixture_chunks()
    service = RevenueCompassService(chunks, vector_store=FakeVectorStore(chunks))

    hybrid = service.corpus.hybrid_search("gross revenue churn definition cancellations downgrades", 10)
    reranked = service.corpus.reranked_search("gross revenue churn definition cancellations downgrades", 10)

    assert hybrid
    assert reranked
    assert all("authority_label" in result for result in reranked)


def test_qdrant_store_degrades_when_unreachable():
    store = QdrantVectorStore(url="http://127.0.0.1:1", collection="does_not_exist")
    assert store.available is False
    assert store.search("gross revenue churn definition cancellations downgrades", 5) == []
    assert store.count() == 0


def test_ready_endpoint_reports_qdrant_state():
    from app.main import app
    from fastapi.testclient import TestClient

    client = TestClient(app)
    body = client.get("/health/ready").json()
    assert body["status"] in {"ready", "degraded"}
    assert body["qdrant"] in {"ready", "degraded-fixture-fallback"}
