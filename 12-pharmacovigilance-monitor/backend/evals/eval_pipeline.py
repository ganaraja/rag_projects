import json
import sys
from pathlib import Path

# Allow running as `python backend/evals/eval_pipeline.py` from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.fixture_store import load_fixture_chunks
from app.rag import PharmacovigilanceService

PROJECT_ROOT = BACKEND_DIR.parent

QUERIES = [
    {
        "query": "elevated transaminases six weeks drug",
        "record_id": "pv-001"
    },
    {
        "query": "hepatotoxicity case report withdrawal",
        "record_id": "pv-001"
    },
    {
        "query": "maculopapular rash eosinophilia ten days",
        "record_id": "pv-002"
    },
    {
        "query": "hypersensitivity reaction case report",
        "record_id": "pv-002"
    },
    {
        "query": "prac signal pancreatitis cumulative review",
        "record_id": "pv-003"
    },
    {
        "query": "ema signal assessment pharmacovigilance",
        "record_id": "pv-003"
    },
    {
        "query": "qt prolongation signal not requiring action",
        "record_id": "pv-004"
    },
    {
        "query": "prac cardiac signal assessment",
        "record_id": "pv-004"
    },
    {
        "query": "drug induced liver injury case series 12 patients",
        "record_id": "pv-005"
    },
    {
        "query": "median latency eight weeks hepatotoxicity",
        "record_id": "pv-005"
    },
    {
        "query": "major adverse cardiovascular events renal impairment",
        "record_id": "pv-006"
    },
    {
        "query": "cohort study cardiovascular risk",
        "record_id": "pv-006"
    },
    {
        "query": "reporting odds ratio above 2 disproportionality",
        "record_id": "pv-007"
    },
    {
        "query": "vigibase signal summary",
        "record_id": "pv-007"
    },
    {
        "query": "acute kidney injury diuretic nsaid",
        "record_id": "pv-008"
    },
    {
        "query": "concurrent use renal adverse event",
        "record_id": "pv-008"
    },
    {
        "query": "pooled relative risk 1.6 meta analysis",
        "record_id": "pv-009"
    },
    {
        "query": "eight studies pooled adverse event",
        "record_id": "pv-009"
    },
    {
        "query": "peripheral neuropathy product information update",
        "record_id": "pv-010"
    },
    {
        "query": "prac neurological signal",
        "record_id": "pv-010"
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
    service = PharmacovigilanceService(load_fixture_chunks())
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
