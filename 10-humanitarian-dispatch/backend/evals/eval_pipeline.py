import json
import sys
from pathlib import Path

# Allow running as `python backend/evals/eval_pipeline.py` from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.fixture_store import load_fixture_chunks
from app.rag import HumanitarianService

PROJECT_ROOT = BACKEND_DIR.parent

QUERIES = [
    {
        "query": "urban search and rescue teams hatay",
        "record_id": "hd-001"
    },
    {
        "query": "earthquake search and rescue deployment",
        "record_id": "hd-001"
    },
    {
        "query": "winterised shelter kits displacement",
        "record_id": "hd-002"
    },
    {
        "query": "temporary sites shelter needs earthquake",
        "record_id": "hd-002"
    },
    {
        "query": "mobile health clinics primary care trauma",
        "record_id": "hd-003"
    },
    {
        "query": "ifrc health response earthquake",
        "record_id": "hd-003"
    },
    {
        "query": "early warning surveillance waterborne disease",
        "record_id": "hd-004"
    },
    {
        "query": "health cluster earthquake surveillance",
        "record_id": "hd-004"
    },
    {
        "query": "protection monitoring displacement family separation",
        "record_id": "hd-005"
    },
    {
        "query": "unhcr northwest syria earthquake",
        "record_id": "hd-005"
    },
    {
        "query": "water trucking 85000 people pipeline repair",
        "record_id": "hd-006"
    },
    {
        "query": "wash response earthquake water",
        "record_id": "hd-006"
    },
    {
        "query": "cash based transfers food assistance markets",
        "record_id": "hd-007"
    },
    {
        "query": "food security earthquake cash",
        "record_id": "hd-007"
    },
    {
        "query": "logistics hubs gaziantep adana dispatch",
        "record_id": "hd-008"
    },
    {
        "query": "cross border relief item logistics",
        "record_id": "hd-008"
    },
    {
        "query": "mental health psychosocial support teams facilities",
        "record_id": "hd-009"
    },
    {
        "query": "mhpss earthquake response",
        "record_id": "hd-009"
    },
    {
        "query": "multi sector needs assessment recovery transition",
        "record_id": "hd-010"
    },
    {
        "query": "post earthquake needs assessment",
        "record_id": "hd-010"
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
    service = HumanitarianService(load_fixture_chunks())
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
