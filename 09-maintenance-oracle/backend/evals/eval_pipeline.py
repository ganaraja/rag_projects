import json
import sys
from pathlib import Path

# Allow running as `python backend/evals/eval_pipeline.py` from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.fixture_store import load_fixture_chunks
from app.rag import MaintenanceService

PROJECT_ROOT = BACKEND_DIR.parent

QUERIES = [
    {
        "query": "main landing gear tire wear inspection",
        "record_id": "mo-001"
    },
    {
        "query": "tire pressure placard check",
        "record_id": "mo-001"
    },
    {
        "query": "hydraulic reservoir servicing full line",
        "record_id": "mo-002"
    },
    {
        "query": "depressurised pump off hydraulic",
        "record_id": "mo-002"
    },
    {
        "query": "flap track corrosion inspection 500 cycles",
        "record_id": "mo-003"
    },
    {
        "query": "airworthiness directive flap track",
        "record_id": "mo-003"
    },
    {
        "query": "fuselage skin lap joint cracking inspection",
        "record_id": "mo-004"
    },
    {
        "query": "airworthiness directive fuselage stations",
        "record_id": "mo-004"
    },
    {
        "query": "mel deferral tire wear limit",
        "record_id": "mo-005"
    },
    {
        "query": "opposite tire same axle serviceable",
        "record_id": "mo-005"
    },
    {
        "query": "mel hydraulic quantity indication fault",
        "record_id": "mo-006"
    },
    {
        "query": "daily reservoir level check deferral",
        "record_id": "mo-006"
    },
    {
        "query": "engine oil quantity service full mark",
        "record_id": "mo-007"
    },
    {
        "query": "engine shut down five minutes oil",
        "record_id": "mo-007"
    },
    {
        "query": "battery voltage charge minimum",
        "record_id": "mo-008"
    },
    {
        "query": "specific gravity each cell battery",
        "record_id": "mo-008"
    },
    {
        "query": "ata chapter 32 landing gear",
        "record_id": "mo-009"
    },
    {
        "query": "ata 100 chapter landing gear systems",
        "record_id": "mo-009"
    },
    {
        "query": "potable water system drain service",
        "record_id": "mo-010"
    },
    {
        "query": "drain valve closed before flight",
        "record_id": "mo-010"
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
    service = MaintenanceService(load_fixture_chunks())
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
