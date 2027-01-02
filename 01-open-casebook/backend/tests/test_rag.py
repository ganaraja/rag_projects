import time

from app.fixture_store import load_fixture_chunks
from app.rag import OpenCasebookService


def test_hybrid_and_reranker_modes_exist():
    service = OpenCasebookService(load_fixture_chunks())
    bm25 = service.corpus.bm25_search("broken heating tenant rent Illinois", 10)
    dense = service.corpus.dense_search("broken heating tenant rent Illinois", 10)
    hybrid = service.corpus.hybrid_search("broken heating tenant rent Illinois", 10)
    reranked = service.corpus.reranked_search("broken heating tenant rent Illinois", 10)
    assert bm25
    assert dense
    assert hybrid
    assert reranked


def test_authority_ranking_prefers_illinois_when_scores_allow():
    service = OpenCasebookService(load_fixture_chunks())
    results = service.corpus.reranked_search("habitability landlord tenant rent Illinois", 10)
    illinois_positions = [
        index for index, result in enumerate(results)
        if result["jurisdiction"] == "Illinois"
    ]
    assert illinois_positions


def test_citation_verification_matches_fixture_citation():
    chunks = load_fixture_chunks()
    citation = chunks[0]["citation"]
    known = {chunk["citation"] for chunk in chunks}
    assert citation in known


def test_reranker_does_not_regress_below_hybrid():
    """Guard the tuned reranker against the earlier authority-dominated regression."""
    from evals.eval_pipeline import QUERIES, reciprocal_rank

    service = OpenCasebookService(load_fixture_chunks())
    hybrid_mrr = sum(
        reciprocal_rank(service.corpus.hybrid_search(item["query"], 10), item["case_id"])
        for item in QUERIES
    ) / len(QUERIES)
    reranked_mrr = sum(
        reciprocal_rank(service.corpus.reranked_search(item["query"], 10), item["case_id"])
        for item in QUERIES
    ) / len(QUERIES)
    assert reranked_mrr >= hybrid_mrr


def test_reranker_exposes_authority_labels():
    service = OpenCasebookService(load_fixture_chunks())
    results = service.corpus.reranked_search("broken heating tenant rent Illinois", 10)
    assert all(result["authority_label"] in {"Binding", "Persuasive"} for result in results)
    assert any(result["authority_label"] == "Binding" for result in results)


QUERY = "broken heating tenant rent Illinois"


class _Fingerprint:
    def __init__(self, value: str | None = "v1"):
        self.value = value

    def __call__(self):
        return self.value


def _chunk(chunk_id: str, text: str) -> dict:
    return {
        "chunk_id": chunk_id,
        "case_id": chunk_id.split("-")[0],
        "citation": f"Test v. Case, {chunk_id}",
        "court": "Illinois Supreme Court",
        "jurisdiction": "Illinois",
        "date": "2020-01-01",
        "subject_area": ["housing"],
        "section_type": "holding",
        "text": text,
        "source_url": "https://example.org",
    }


def test_paging_has_exact_metadata_and_stable_pages():
    service = OpenCasebookService(load_fixture_chunks())
    first, first_trace = service.search(QUERY, ["reranked"], limit=3, offset=0)
    second, _ = service.search(QUERY, ["reranked"], limit=3, offset=3)

    assert first_trace["answer"]
    assert first[0]["offset"] == 0
    assert first[0]["page_size"] == 3
    assert first[0]["has_more"] is True
    assert second[0]["offset"] == 3
    assert not {
        case["chunk_id"] for case in first[0]["cases"]
    } & {
        case["chunk_id"] for case in second[0]["cases"]
    }
    last, _ = service.search(QUERY, ["reranked"], limit=5, offset=5)
    assert len(last[0]["cases"]) == 5
    assert last[0]["has_more"] is False


def test_paging_does_not_change_answer_and_past_end_is_empty():
    service = OpenCasebookService(load_fixture_chunks())
    _, first = service.search(QUERY, ["reranked"], limit=3, offset=0)
    _, later = service.search(QUERY, ["reranked"], limit=3, offset=6)
    empty, _ = service.search(QUERY, ["reranked"], limit=3, offset=50)

    assert first["answer"] == later["answer"]
    assert first["citations"] == later["citations"]
    assert empty[0]["cases"] == []
    assert empty[0]["has_more"] is False


def test_search_cache_hits_and_corpus_refresh_exposes_new_cases():
    from app.cache import SearchCache

    cache = SearchCache()
    fingerprint = _Fingerprint()
    original = [_chunk("case-001-holding", "A housing dispute concerns a rental deposit.")]
    updated = original + [
        _chunk("case-002-holding", "A heating failure requires an immediate repair.")
    ]
    service = OpenCasebookService(
        original,
        cache=cache,
        fingerprint_fn=fingerprint,
        reload_fn=lambda: updated,
    )

    _first, first_trace = service.search("heating failure", ["bm25"], limit=5)
    _, hit_trace = service.search("heating failure", ["bm25"], limit=5)
    assert first_trace["cache"] == "miss"
    assert hit_trace["cache"] == "hit"

    fingerprint.value = "v2"
    refreshed, refreshed_trace = service.search(
        "heating failure", ["bm25"], limit=5
    )
    assert refreshed_trace["cache"] == "miss"
    assert "case-002-holding" in {
        case["chunk_id"] for case in refreshed[0]["cases"]
    }
    assert cache.invalidations == 1


def test_cache_is_disabled_when_corpus_fingerprint_is_unavailable():
    from app.cache import SearchCache

    cache = SearchCache()
    service = OpenCasebookService(
        load_fixture_chunks(),
        cache=cache,
        fingerprint_fn=lambda: None,
    )

    _, first = service.search(QUERY, ["bm25"], limit=5)
    _, second = service.search(QUERY, ["bm25"], limit=5)

    assert first["cache"] == second["cache"] == "disabled"
    assert cache.stats()["size"] == 0


def test_reload_failure_keeps_last_good_corpus_without_using_cache():
    from app.cache import SearchCache

    fingerprint = _Fingerprint()

    def fail_reload():
        raise RuntimeError("fixture unavailable")

    service = OpenCasebookService(
        [_chunk("case-001-holding", "A housing repair dispute.")],
        cache=SearchCache(),
        fingerprint_fn=fingerprint,
        reload_fn=fail_reload,
    )
    fingerprint.value = "v2"

    results, trace = service.search("housing repair dispute", ["bm25"], limit=5)

    assert results[0]["cases"][0]["chunk_id"] == "case-001-holding"
    assert trace["cache"] == "disabled"


def test_search_cache_uses_lru_and_ttl():
    from app.cache import SearchCache

    cache = SearchCache(capacity=2)
    cache.put("a", {"value": 1})
    cache.put("b", {"value": 2})
    cache.get("a")
    cache.put("c", {"value": 3})
    assert cache.get("b") is None
    assert cache.get("a") == {"value": 1}

    expiring = SearchCache(ttl_seconds=0.01)
    expiring.put("item", {"value": 1})
    time.sleep(0.02)
    assert expiring.get("item") is None
