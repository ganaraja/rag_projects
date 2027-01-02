import json
import sys
from pathlib import Path

# Allow running as `python backend/evals/eval_pipeline.py` from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.fixture_store import load_fixture_chunks
from app.rag import ResearchSynthService

PROJECT_ROOT = BACKEND_DIR.parent

QUERIES = [
    {
        "query": "pembrolizumab plus chemotherapy overall survival nsclc",
        "record_id": "rs-001"
    },
    {
        "query": "randomized trial immunotherapy lung cancer",
        "record_id": "rs-001"
    },
    {
        "query": "pembrolizumab combination risk of death 28 percent",
        "record_id": "rs-002"
    },
    {
        "query": "keynote 189 five year survival",
        "record_id": "rs-002"
    },
    {
        "query": "checkpoint inhibitors moderate certainty survival",
        "record_id": "rs-003"
    },
    {
        "query": "systematic review 14 trials immunotherapy",
        "record_id": "rs-003"
    },
    {
        "query": "pd-l1 above 50 percent objective response rate",
        "record_id": "rs-004"
    },
    {
        "query": "biomarker first line immunotherapy",
        "record_id": "rs-004"
    },
    {
        "query": "immune related adverse events 31 percent",
        "record_id": "rs-005"
    },
    {
        "query": "thyroid dysfunction pneumonitis toxicity",
        "record_id": "rs-005"
    },
    {
        "query": "tumor mutational burden response pd-l1",
        "record_id": "rs-006"
    },
    {
        "query": "tmb biomarker survival prediction",
        "record_id": "rs-006"
    },
    {
        "query": "optimal sequencing immunotherapy chemotherapy",
        "record_id": "rs-007"
    },
    {
        "query": "insufficient evidence treatment sequencing",
        "record_id": "rs-007"
    },
    {
        "query": "adjuvant immunotherapy disease free survival resected",
        "record_id": "rs-008"
    },
    {
        "query": "stage ii iii nsclc trial",
        "record_id": "rs-008"
    },
    {
        "query": "real world effectiveness lower than trial efficacy",
        "record_id": "rs-009"
    },
    {
        "query": "42 percent first line immunotherapy",
        "record_id": "rs-009"
    },
    {
        "query": "primary resistance checkpoint blockade neoantigen",
        "record_id": "rs-010"
    },
    {
        "query": "immunosuppressive stroma resistance mechanism",
        "record_id": "rs-010"
    }
]


def reciprocal_rank(results: list[dict], relevant_id: str) -> float:
    for rank, result in enumerate(results, start=1):
        if result["record_id"] == relevant_id:
            return 1.0 / rank
    return 0.0


def precision_at(results: list[dict], relevant_id: str, k: int) -> float:
    hits = sum(result["record_id"] == relevant_id for result in results[:k])
    return hits / k


def main():
    service = ResearchSynthService(load_fixture_chunks())
    modes = ["bm25", "dense", "hybrid", "reranked"]
    report = {mode: {"MRR": 0.0, "P@10": 0.0, "hits": 0} for mode in modes}

    for item in QUERIES:
        for mode in modes:
            if mode == "bm25":
                results = service.corpus.bm25_search(item["query"], 10)
            elif mode == "dense":
                results = service.corpus.dense_search(item["query"], 10)
            elif mode == "hybrid":
                results = service.corpus.hybrid_search(item["query"], 10)
            else:
                results = service.corpus.reranked_search(item["query"], 10)

            relevant_id = item["record_id"]
            rank = reciprocal_rank(results, relevant_id)
            report[mode]["MRR"] += rank
            report[mode]["P@10"] += precision_at(results, relevant_id, 10)
            report[mode]["hits"] += int(any(result["record_id"] == relevant_id for result in results[:10]))

    count = len(QUERIES)
    for mode in modes:
        report[mode]["MRR"] = round(report[mode]["MRR"] / count, 4)
        report[mode]["P@10"] = round(report[mode]["P@10"] / count, 4)
        report[mode]["hit_rate"] = round(report[mode]["hits"] / count, 4)

    output_dir = PROJECT_ROOT / "results"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "evaluation.json"
    output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
