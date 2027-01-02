import json
import sys
from pathlib import Path

# Allow running as `python backend/evals/eval_pipeline.py` from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.fixture_store import load_fixture_chunks
from app.rag import EnvironmentalService

PROJECT_ROOT = BACKEND_DIR.parent

QUERIES = [
    {
        "query": "major source hazardous air pollutants mact",
        "record_id": "ea-001"
    },
    {
        "query": "neshap maximum achievable control technology",
        "record_id": "ea-001"
    },
    {
        "query": "prevention of significant deterioration permit",
        "record_id": "ea-002"
    },
    {
        "query": "best available control technology major modification",
        "record_id": "ea-002"
    },
    {
        "query": "toxic release inventory annual reporting threshold",
        "record_id": "ea-003"
    },
    {
        "query": "tri listed chemicals report",
        "record_id": "ea-003"
    },
    {
        "query": "npdes permit point source discharge",
        "record_id": "ea-004"
    },
    {
        "query": "waters of the united states discharge permit",
        "record_id": "ea-004"
    },
    {
        "query": "permit to install air contaminant source ohio",
        "record_id": "ea-005"
    },
    {
        "query": "oac 3745-31 pti",
        "record_id": "ea-005"
    },
    {
        "query": "visible emissions 20 percent opacity",
        "record_id": "ea-006"
    },
    {
        "query": "particulate emission limit stack",
        "record_id": "ea-006"
    },
    {
        "query": "construction permit new modified source",
        "record_id": "ea-007"
    },
    {
        "query": "west virginia air quality 45 csr 13",
        "record_id": "ea-007"
    },
    {
        "query": "west virginia npdes permit state waters",
        "record_id": "ea-008"
    },
    {
        "query": "water pollution discharge permit wv",
        "record_id": "ea-008"
    },
    {
        "query": "new source performance standards emission limits",
        "record_id": "ea-009"
    },
    {
        "query": "nsps stationary source category",
        "record_id": "ea-009"
    },
    {
        "query": "periodic performance testing recordkeeping",
        "record_id": "ea-010"
    },
    {
        "query": "neshap subpart affected sources",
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
    service = EnvironmentalService(load_fixture_chunks())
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
