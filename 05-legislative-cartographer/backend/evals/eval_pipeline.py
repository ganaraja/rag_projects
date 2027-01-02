import json
import sys
from pathlib import Path

# Allow running as `python backend/evals/eval_pipeline.py` from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.fixture_store import load_fixture_chunks
from app.rag import LegislativeService

PROJECT_ROOT = BACKEND_DIR.parent

QUERIES = [
    {
        "query": "base height limit height district",
        "record_id": "lc-001"
    },
    {
        "query": "zoning height district overlay modification",
        "record_id": "lc-001"
    },
    {
        "query": "floor area ratio limit lot area",
        "record_id": "lc-002"
    },
    {
        "query": "far by zone height district",
        "record_id": "lc-002"
    },
    {
        "query": "required parking dwelling units transit reduction",
        "record_id": "lc-003"
    },
    {
        "query": "parking calculation mixed use",
        "record_id": "lc-003"
    },
    {
        "query": "zoning exception adjustment general plan",
        "record_id": "lc-004"
    },
    {
        "query": "variance development standard",
        "record_id": "lc-004"
    },
    {
        "query": "seismic design category d ground motion",
        "record_id": "lc-005"
    },
    {
        "query": "california building code 1613 seismic",
        "record_id": "lc-005"
    },
    {
        "query": "site class soil properties spectral response",
        "record_id": "lc-006"
    },
    {
        "query": "seismic site classification",
        "record_id": "lc-006"
    },
    {
        "query": "ceqa infill exemption five acres",
        "record_id": "lc-007"
    },
    {
        "query": "infill project general plan consistency",
        "record_id": "lc-007"
    },
    {
        "query": "ceqa significance determination checklist",
        "record_id": "lc-008"
    },
    {
        "query": "lead agency significant effect",
        "record_id": "lc-008"
    },
    {
        "query": "ceqa existing facilities exemption",
        "record_id": "lc-009"
    },
    {
        "query": "minor alteration no expansion of use",
        "record_id": "lc-009"
    },
    {
        "query": "density bonus affordable housing percentage",
        "record_id": "lc-010"
    },
    {
        "query": "zoning density bonus units",
        "record_id": "lc-010"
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
    service = LegislativeService(load_fixture_chunks())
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
