import json
import sys
from pathlib import Path

# Allow running as `python backend/evals/eval_pipeline.py` from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.fixture_store import load_fixture_chunks
from app.rag import StackOverflowService

PROJECT_ROOT = BACKEND_DIR.parent

QUERIES = [
    {
        "query": "cannot read property map of undefined",
        "record_id": "so-001"
    },
    {
        "query": "typeerror map undefined javascript",
        "record_id": "so-001"
    },
    {
        "query": "array map returns new array",
        "record_id": "so-002"
    },
    {
        "query": "mdn array map documentation",
        "record_id": "so-002"
    },
    {
        "query": "await in a loop sequential async",
        "record_id": "so-003"
    },
    {
        "query": "promise all vs for await",
        "record_id": "so-003"
    },
    {
        "query": "promise all rejects on first failure",
        "record_id": "so-004"
    },
    {
        "query": "mdn promise all",
        "record_id": "so-004"
    },
    {
        "query": "pandas settingwithcopywarning fix",
        "record_id": "so-005"
    },
    {
        "query": "assign to slice dataframe warning",
        "record_id": "so-005"
    },
    {
        "query": "asyncio run cannot be called from running event loop",
        "record_id": "so-006"
    },
    {
        "query": "nested event loop python error",
        "record_id": "so-006"
    },
    {
        "query": "typescript type narrowing union",
        "record_id": "so-007"
    },
    {
        "query": "type guard typeof in instanceof",
        "record_id": "so-007"
    },
    {
        "query": "typescript generic constraint extends",
        "record_id": "so-008"
    },
    {
        "query": "keyof generic property name",
        "record_id": "so-008"
    },
    {
        "query": "useeffect infinite loop setstate",
        "record_id": "so-009"
    },
    {
        "query": "react effect runs every render",
        "record_id": "so-009"
    },
    {
        "query": "react list key index problem",
        "record_id": "so-010"
    },
    {
        "query": "stable key for list items",
        "record_id": "so-010"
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
    service = StackOverflowService(load_fixture_chunks())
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
