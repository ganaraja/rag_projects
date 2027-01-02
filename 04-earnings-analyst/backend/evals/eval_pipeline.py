import json
import sys
from pathlib import Path

# Allow running as `python backend/evals/eval_pipeline.py` from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.fixture_store import load_fixture_chunks
from app.rag import EarningsAnalystService

PROJECT_ROOT = BACKEND_DIR.parent

QUERIES = [
    {
        "query": "subscription revenue recognised ratably",
        "record_id": "ea-001"
    },
    {
        "query": "revenue recognition policy 10-K",
        "record_id": "ea-001"
    },
    {
        "query": "asc 606 performance obligation allocation",
        "record_id": "ea-002"
    },
    {
        "query": "transaction price standalone selling price",
        "record_id": "ea-002"
    },
    {
        "query": "segment reporting operating income",
        "record_id": "ea-003"
    },
    {
        "query": "two reportable segments cloud services",
        "record_id": "ea-003"
    },
    {
        "query": "customer concentration risk renewal",
        "record_id": "ea-004"
    },
    {
        "query": "top customers percentage of revenue",
        "record_id": "ea-004"
    },
    {
        "query": "operating cash flow funds capex",
        "record_id": "ea-005"
    },
    {
        "query": "liquidity credit facility share repurchase",
        "record_id": "ea-005"
    },
    {
        "query": "revolving credit facility leverage covenant",
        "record_id": "ea-006"
    },
    {
        "query": "sofr plus basis points debt",
        "record_id": "ea-006"
    },
    {
        "query": "goodwill impairment annual test",
        "record_id": "ea-007"
    },
    {
        "query": "carrying value exceeds fair value",
        "record_id": "ea-007"
    },
    {
        "query": "gross margin improvement product mix",
        "record_id": "ea-008"
    },
    {
        "query": "basis points margin expansion",
        "record_id": "ea-008"
    },
    {
        "query": "raised full year revenue guidance",
        "record_id": "ea-009"
    },
    {
        "query": "8-K results of operations outlook",
        "record_id": "ea-009"
    },
    {
        "query": "net revenue retention 112 percent",
        "record_id": "ea-010"
    },
    {
        "query": "smb churn expansion existing accounts",
        "record_id": "ea-010"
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
    service = EarningsAnalystService(load_fixture_chunks())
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
