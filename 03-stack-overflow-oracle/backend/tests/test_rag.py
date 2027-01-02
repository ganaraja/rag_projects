import time

from app.fixture_store import load_fixture_chunks
from app.rag import StackOverflowService


def test_hybrid_and_reranker_modes_exist():
    service = StackOverflowService(load_fixture_chunks())
    bm25 = service.corpus.bm25_search("cannot read property map of undefined", 10)
    dense = service.corpus.dense_search("cannot read property map of undefined", 10)
    hybrid = service.corpus.hybrid_search("cannot read property map of undefined", 10)
    reranked = service.corpus.reranked_search("cannot read property map of undefined", 10)
    assert bm25
    assert dense
    assert hybrid
    assert reranked


def test_authority_ranking_prefers_primary_authority_when_scores_allow():
    service = StackOverflowService(load_fixture_chunks())
    results = service.corpus.reranked_search("cannot read property map of undefined", 10)
    primary_positions = [
        index for index, result in enumerate(results)
        if result["authority"] == "Stack Overflow"
    ]
    assert primary_positions


def test_citation_verification_matches_fixture_citation():
    chunks = load_fixture_chunks()
    citation = chunks[0]["citation"]
    known = {chunk["citation"] for chunk in chunks}
    assert citation in known


def test_reranker_does_not_regress_below_hybrid():
    """Guard the tuned reranker against the earlier authority-dominated regression."""
    from evals.eval_pipeline import QUERIES, reciprocal_rank

    service = StackOverflowService(load_fixture_chunks())
    hybrid_mrr = sum(
        reciprocal_rank(service.corpus.hybrid_search(item["query"], 10), item["record_id"])
        for item in QUERIES
    ) / len(QUERIES)
    reranked_mrr = sum(
        reciprocal_rank(service.corpus.reranked_search(item["query"], 10), item["record_id"])
        for item in QUERIES
    ) / len(QUERIES)
    assert reranked_mrr >= hybrid_mrr


def test_reranker_exposes_authority_labels():
    service = StackOverflowService(load_fixture_chunks())
    results = service.corpus.reranked_search("cannot read property map of undefined", 10)
    assert all(
        result["authority_label"] in {"Accepted", "Community"}
        for result in results
    )
    assert any(result["authority_label"] == "Accepted" for result in results)


QUERY = "cannot read property map of undefined"


class _Fingerprint:
    """Stand-in for the corpus fingerprint so tests can simulate a corpus change."""

    def __init__(self, value: str | None = "v1"):
        self.value = value

    def __call__(self):
        return self.value


def _chunk(chunk_id: str, text: str) -> dict:
    return {
        "chunk_id": chunk_id,
        "record_id": chunk_id.split("-")[0],
        "citation": f"Test Source, {chunk_id}",
        "authority": "WHO",
        "scope": "Global",
        "date": "2020-01-01",
        "subject_area": ["test"],
        "section_type": "guideline",
        "text": text,
        "source_url": "https://example.org",
    }


def test_paging_returns_page_metadata_and_no_overlap():
    service = StackOverflowService(load_fixture_chunks())
    first, _ = service.search(QUERY, ["reranked"], limit=3, offset=0)
    second, _ = service.search(QUERY, ["reranked"], limit=3, offset=3)

    assert first[0]["offset"] == 0
    assert second[0]["offset"] == 3
    assert first[0]["page_size"] == 3
    assert len(first[0]["cases"]) == 3
    assert first[0]["has_more"] is True
    first_ids = {case["chunk_id"] for case in first[0]["cases"]}
    second_ids = {case["chunk_id"] for case in second[0]["cases"]}
    assert not first_ids & second_ids


def test_has_more_is_false_on_a_page_that_ends_the_ranking():
    service = StackOverflowService(load_fixture_chunks())
    last, _ = service.search(QUERY, ["reranked"], limit=5, offset=5)
    assert last[0]["has_more"] is False


def test_past_the_end_returns_an_empty_page_without_error():
    service = StackOverflowService(load_fixture_chunks())
    empty, _ = service.search(QUERY, ["reranked"], limit=5, offset=50)
    assert empty[0]["cases"] == []
    assert empty[0]["has_more"] is False


def test_paging_is_stable_against_the_unpaged_ranking():
    service = StackOverflowService(load_fixture_chunks())
    full = service.corpus.reranked_search(QUERY, 10)
    window, _ = service.search(QUERY, ["reranked"], limit=4, offset=4)
    assert [case["chunk_id"] for case in window[0]["cases"]] == [
        case["chunk_id"] for case in full[4:8]
    ]


def test_answer_is_composed_from_the_top_of_the_ranking_when_paged():
    service = StackOverflowService(load_fixture_chunks())
    _, first = service.search(QUERY, ["reranked"], limit=3, offset=0)
    _, deeper = service.search(QUERY, ["reranked"], limit=3, offset=6)
    assert first["answer"] == deeper["answer"]
    assert first["citations"] == deeper["citations"]


def test_ranking_is_deterministic_across_repeated_calls():
    """Ties must break on chunk_id, or paging returns a chunk on two pages."""
    service = StackOverflowService(load_fixture_chunks())
    for mode in ("bm25", "dense", "hybrid", "reranked"):
        orders = [
            [case["chunk_id"] for case in service.search(QUERY, [mode], limit=10)[0][0]["cases"]]
            for _ in range(5)
        ]
        assert all(order == orders[0] for order in orders), mode


def test_pages_never_repeat_a_chunk_across_the_whole_ranking():
    service = StackOverflowService(load_fixture_chunks())
    seen: list[str] = []
    for offset in range(0, 10, 3):
        page, _ = service.search(QUERY, ["reranked"], limit=3, offset=offset)
        seen.extend(case["chunk_id"] for case in page[0]["cases"])
    assert len(seen) == len(set(seen))


def test_repeated_search_is_served_from_cache():
    from app.cache import SearchCache

    cache = SearchCache()
    service = StackOverflowService(load_fixture_chunks(), cache=cache, fingerprint_fn=_Fingerprint())
    _, first = service.search(QUERY, ["reranked"], limit=5, offset=0)
    _, second = service.search(QUERY, ["reranked"], limit=5, offset=0)

    assert first["cache"] == "miss"
    assert second["cache"] == "hit"
    assert cache.hits == 1


def test_cached_result_matches_an_uncached_one():
    from app.cache import SearchCache

    chunks = load_fixture_chunks()
    cached = StackOverflowService(chunks, cache=SearchCache(), fingerprint_fn=_Fingerprint())
    cached.search(QUERY, ["bm25", "reranked"], limit=5, offset=0)
    warm, _ = cached.search(QUERY, ["bm25", "reranked"], limit=5, offset=0)

    cold, _ = StackOverflowService(chunks, fingerprint_fn=_Fingerprint()).search(
        QUERY, ["bm25", "reranked"], limit=5, offset=0
    )
    assert [m["cases"] for m in warm] == [m["cases"] for m in cold]


def test_different_pages_are_cached_separately():
    from app.cache import SearchCache

    cache = SearchCache()
    service = StackOverflowService(load_fixture_chunks(), cache=cache, fingerprint_fn=_Fingerprint())
    service.search(QUERY, ["reranked"], limit=3, offset=0)
    _, second = service.search(QUERY, ["reranked"], limit=3, offset=3)
    assert second["cache"] == "miss"


def test_corpus_change_invalidates_cached_results():
    from app.cache import SearchCache

    cache = SearchCache()
    fingerprint = _Fingerprint("v1")
    service = StackOverflowService(
        load_fixture_chunks(),
        cache=cache,
        fingerprint_fn=fingerprint,
        reload_fn=load_fixture_chunks,
    )
    service.search(QUERY, ["reranked"], limit=5, offset=0)
    assert cache.stats()["size"] == 1

    fingerprint.value = "v2"
    _, after = service.search(QUERY, ["reranked"], limit=5, offset=0)

    assert after["cache"] == "miss"
    assert cache.invalidations == 1
    assert cache.stats()["size"] == 1


def test_newly_indexed_chunk_is_retrievable_and_not_screened_by_cache():
    """The core freshness guarantee: a new record must appear, not a stale page."""
    from app.cache import SearchCache

    cache = SearchCache()
    fingerprint = _Fingerprint("v1")
    corpus = [_chunk("fm-001-guideline", "Fever requires assessment for danger signs.")]
    new_corpus = corpus + [
        _chunk("fm-002-guideline", "Fever triage must record hydration before referral.")
    ]

    service = StackOverflowService(
        corpus, cache=cache, fingerprint_fn=fingerprint, reload_fn=lambda: new_corpus
    )
    first, _ = service.search("fever triage hydration", ["bm25"], limit=10, offset=0)
    assert [c["chunk_id"] for c in first[0]["cases"]] == ["fm-001-guideline"]

    fingerprint.value = "v2"
    after, trace = service.search("fever triage hydration", ["bm25"], limit=10, offset=0)

    ids = [c["chunk_id"] for c in after[0]["cases"]]
    assert "fm-002-guideline" in ids
    assert trace["cache"] == "miss"
    assert ids[0] == "fm-002-guideline"


def test_corpus_reload_failure_keeps_serving_previous_snapshot():
    from app.cache import SearchCache

    fingerprint = _Fingerprint("v1")

    def boom():
        raise RuntimeError("corpus unreadable")

    service = StackOverflowService(
        [_chunk("fm-001-guideline", "Fever requires assessment.")],
        cache=SearchCache(),
        fingerprint_fn=fingerprint,
        reload_fn=boom,
    )
    fingerprint.value = "v2"
    results, _ = service.search("fever assessment", ["bm25"], limit=5, offset=0)
    assert [c["chunk_id"] for c in results[0]["cases"]] == ["fm-001-guideline"]


def test_cache_is_disabled_when_fingerprint_is_unavailable():
    from app.cache import SearchCache

    cache = SearchCache()
    service = StackOverflowService(load_fixture_chunks(), cache=cache, fingerprint_fn=_Fingerprint(None))
    _, first = service.search(QUERY, ["reranked"], limit=5, offset=0)
    _, second = service.search(QUERY, ["reranked"], limit=5, offset=0)
    assert first["cache"] == "disabled"
    assert second["cache"] == "disabled"
    assert cache.stats()["size"] == 0


def test_cache_evicts_least_recently_used_entry():
    from app.cache import SearchCache

    cache = SearchCache(capacity=2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.get("a")          # "a" is now the most recently used.
    cache.put("c", 3)       # Should evict "b", not "a".

    assert cache.get("a") == 1
    assert cache.get("b") is None
    assert cache.get("c") == 3
    assert cache.evictions == 1


def test_cache_entries_expire_after_ttl():
    from app.cache import SearchCache

    cache = SearchCache(ttl_seconds=0.01)
    cache.put("a", 1)
    time.sleep(0.02)
    assert cache.get("a") is None
    assert cache.evictions == 1


QUERY = "cannot read property map of undefined"


class _Fingerprint:
    """Stand-in for the corpus fingerprint so tests can simulate a corpus change."""

    def __init__(self, value: str | None = "v1"):
        self.value = value

    def __call__(self):
        return self.value


def _chunk(chunk_id: str, text: str) -> dict:
    return {
        "chunk_id": chunk_id,
        "record_id": chunk_id.split("-")[0],
        "citation": f"Test Source, {chunk_id}",
        "authority": "WHO",
        "scope": "Global",
        "date": "2020-01-01",
        "subject_area": ["test"],
        "section_type": "guideline",
        "text": text,
        "source_url": "https://example.org",
    }


def test_paging_returns_page_metadata_and_no_overlap():
    service = StackOverflowService(load_fixture_chunks())
    first, _ = service.search(QUERY, ["reranked"], limit=3, offset=0)
    second, _ = service.search(QUERY, ["reranked"], limit=3, offset=3)

    assert first[0]["offset"] == 0
    assert second[0]["offset"] == 3
    assert first[0]["page_size"] == 3
    assert len(first[0]["cases"]) == 3
    assert first[0]["has_more"] is True
    first_ids = {case["chunk_id"] for case in first[0]["cases"]}
    second_ids = {case["chunk_id"] for case in second[0]["cases"]}
    assert not first_ids & second_ids


def test_has_more_is_false_on_a_page_that_ends_the_ranking():
    service = StackOverflowService(load_fixture_chunks())
    last, _ = service.search(QUERY, ["reranked"], limit=5, offset=5)
    assert last[0]["has_more"] is False


def test_past_the_end_returns_an_empty_page_without_error():
    service = StackOverflowService(load_fixture_chunks())
    empty, _ = service.search(QUERY, ["reranked"], limit=5, offset=50)
    assert empty[0]["cases"] == []
    assert empty[0]["has_more"] is False


def test_paging_is_stable_against_the_unpaged_ranking():
    service = StackOverflowService(load_fixture_chunks())
    full = service.corpus.reranked_search(QUERY, 10)
    window, _ = service.search(QUERY, ["reranked"], limit=4, offset=4)
    assert [case["chunk_id"] for case in window[0]["cases"]] == [
        case["chunk_id"] for case in full[4:8]
    ]


def test_answer_is_composed_from_the_top_of_the_ranking_when_paged():
    service = StackOverflowService(load_fixture_chunks())
    _, first = service.search(QUERY, ["reranked"], limit=3, offset=0)
    _, deeper = service.search(QUERY, ["reranked"], limit=3, offset=6)
    assert first["answer"] == deeper["answer"]
    assert first["citations"] == deeper["citations"]


def test_ranking_is_deterministic_across_repeated_calls():
    """Ties must break on chunk_id, or paging returns a chunk on two pages."""
    service = StackOverflowService(load_fixture_chunks())
    for mode in ("bm25", "dense", "hybrid", "reranked"):
        orders = [
            [case["chunk_id"] for case in service.search(QUERY, [mode], limit=10)[0][0]["cases"]]
            for _ in range(5)
        ]
        assert all(order == orders[0] for order in orders), mode


def test_pages_never_repeat_a_chunk_across_the_whole_ranking():
    service = StackOverflowService(load_fixture_chunks())
    seen: list[str] = []
    for offset in range(0, 10, 3):
        page, _ = service.search(QUERY, ["reranked"], limit=3, offset=offset)
        seen.extend(case["chunk_id"] for case in page[0]["cases"])
    assert len(seen) == len(set(seen))


def test_repeated_search_is_served_from_cache():
    from app.cache import SearchCache

    cache = SearchCache()
    service = StackOverflowService(load_fixture_chunks(), cache=cache, fingerprint_fn=_Fingerprint())
    _, first = service.search(QUERY, ["reranked"], limit=5, offset=0)
    _, second = service.search(QUERY, ["reranked"], limit=5, offset=0)

    assert first["cache"] == "miss"
    assert second["cache"] == "hit"
    assert cache.hits == 1


def test_cached_result_matches_an_uncached_one():
    from app.cache import SearchCache

    chunks = load_fixture_chunks()
    cached = StackOverflowService(chunks, cache=SearchCache(), fingerprint_fn=_Fingerprint())
    cached.search(QUERY, ["bm25", "reranked"], limit=5, offset=0)
    warm, _ = cached.search(QUERY, ["bm25", "reranked"], limit=5, offset=0)

    cold, _ = StackOverflowService(chunks, fingerprint_fn=_Fingerprint()).search(
        QUERY, ["bm25", "reranked"], limit=5, offset=0
    )
    assert [m["cases"] for m in warm] == [m["cases"] for m in cold]


def test_different_pages_are_cached_separately():
    from app.cache import SearchCache

    cache = SearchCache()
    service = StackOverflowService(load_fixture_chunks(), cache=cache, fingerprint_fn=_Fingerprint())
    service.search(QUERY, ["reranked"], limit=3, offset=0)
    _, second = service.search(QUERY, ["reranked"], limit=3, offset=3)
    assert second["cache"] == "miss"


def test_corpus_change_invalidates_cached_results():
    from app.cache import SearchCache

    cache = SearchCache()
    fingerprint = _Fingerprint("v1")
    service = StackOverflowService(
        load_fixture_chunks(),
        cache=cache,
        fingerprint_fn=fingerprint,
        reload_fn=load_fixture_chunks,
    )
    service.search(QUERY, ["reranked"], limit=5, offset=0)
    assert cache.stats()["size"] == 1

    fingerprint.value = "v2"
    _, after = service.search(QUERY, ["reranked"], limit=5, offset=0)

    assert after["cache"] == "miss"
    assert cache.invalidations == 1
    assert cache.stats()["size"] == 1


def test_newly_indexed_chunk_is_retrievable_and_not_screened_by_cache():
    """The core freshness guarantee: a new record must appear, not a stale page."""
    from app.cache import SearchCache

    cache = SearchCache()
    fingerprint = _Fingerprint("v1")
    corpus = [_chunk("fm-001-guideline", "Fever requires assessment for danger signs.")]
    new_corpus = corpus + [
        _chunk("fm-002-guideline", "Fever triage must record hydration before referral.")
    ]

    service = StackOverflowService(
        corpus, cache=cache, fingerprint_fn=fingerprint, reload_fn=lambda: new_corpus
    )
    first, _ = service.search("fever triage hydration", ["bm25"], limit=10, offset=0)
    assert [c["chunk_id"] for c in first[0]["cases"]] == ["fm-001-guideline"]

    fingerprint.value = "v2"
    after, trace = service.search("fever triage hydration", ["bm25"], limit=10, offset=0)

    ids = [c["chunk_id"] for c in after[0]["cases"]]
    assert "fm-002-guideline" in ids
    assert trace["cache"] == "miss"
    assert ids[0] == "fm-002-guideline"


def test_corpus_reload_failure_keeps_serving_previous_snapshot():
    from app.cache import SearchCache

    fingerprint = _Fingerprint("v1")

    def boom():
        raise RuntimeError("corpus unreadable")

    service = StackOverflowService(
        [_chunk("fm-001-guideline", "Fever requires assessment.")],
        cache=SearchCache(),
        fingerprint_fn=fingerprint,
        reload_fn=boom,
    )
    fingerprint.value = "v2"
    results, _ = service.search("fever assessment", ["bm25"], limit=5, offset=0)
    assert [c["chunk_id"] for c in results[0]["cases"]] == ["fm-001-guideline"]


def test_cache_is_disabled_when_fingerprint_is_unavailable():
    from app.cache import SearchCache

    cache = SearchCache()
    service = StackOverflowService(load_fixture_chunks(), cache=cache, fingerprint_fn=_Fingerprint(None))
    _, first = service.search(QUERY, ["reranked"], limit=5, offset=0)
    _, second = service.search(QUERY, ["reranked"], limit=5, offset=0)
    assert first["cache"] == "disabled"
    assert second["cache"] == "disabled"
    assert cache.stats()["size"] == 0


def test_cache_evicts_least_recently_used_entry():
    from app.cache import SearchCache

    cache = SearchCache(capacity=2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.get("a")          # "a" is now the most recently used.
    cache.put("c", 3)       # Should evict "b", not "a".

    assert cache.get("a") == 1
    assert cache.get("b") is None
    assert cache.get("c") == 3
    assert cache.evictions == 1


def test_cache_entries_expire_after_ttl():
    from app.cache import SearchCache

    cache = SearchCache(ttl_seconds=0.01)
    cache.put("a", 1)
    time.sleep(0.02)
    assert cache.get("a") is None
    assert cache.evictions == 1
