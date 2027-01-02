import json
import sys
from pathlib import Path

# Allow running as `python backend/evals/eval_pipeline.py` from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.fixture_store import load_fixture_chunks
from app.rag import RevenueCompassService

PROJECT_ROOT = BACKEND_DIR.parent

QUERIES = [
    {
        "query": "gross revenue churn definition cancellations downgrades",
        "record_id": "rc-001"
    },
    {
        "query": "lost recurring revenue starting revenue",
        "record_id": "rc-001"
    },
    {
        "query": "net revenue retention expansion contraction churn",
        "record_id": "rc-002"
    },
    {
        "query": "nrr formula starting revenue",
        "record_id": "rc-002"
    },
    {
        "query": "recurring revenue recognised ratably subscription term",
        "record_id": "rc-003"
    },
    {
        "query": "excludes professional services revenue",
        "record_id": "rc-003"
    },
    {
        "query": "subscription fact table one row per month",
        "record_id": "rc-004"
    },
    {
        "query": "mrr seats status subscription model",
        "record_id": "rc-004"
    },
    {
        "query": "active account billable user action 30 days",
        "record_id": "rc-005"
    },
    {
        "query": "engagement definition active account",
        "record_id": "rc-005"
    },
    {
        "query": "annual recurring revenue annualised active contracts",
        "record_id": "rc-006"
    },
    {
        "query": "arr end of period definition",
        "record_id": "rc-006"
    },
    {
        "query": "logo churn cancelled accounts start of period",
        "record_id": "rc-007"
    },
    {
        "query": "account churn count definition",
        "record_id": "rc-007"
    },
    {
        "query": "account dimension segment region plan",
        "record_id": "rc-008"
    },
    {
        "query": "dim account current owner",
        "record_id": "rc-008"
    },
    {
        "query": "expansion revenue seat additions upgrades",
        "record_id": "rc-009"
    },
    {
        "query": "incremental recurring revenue overages",
        "record_id": "rc-009"
    },
    {
        "query": "quarterly close fifth business day",
        "record_id": "rc-010"
    },
    {
        "query": "metrics restated after close",
        "record_id": "rc-010"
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
    service = RevenueCompassService(load_fixture_chunks())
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
