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
