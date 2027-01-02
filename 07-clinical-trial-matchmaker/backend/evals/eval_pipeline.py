import json
import sys
from pathlib import Path

# Allow running as `python backend/evals/eval_pipeline.py` from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.fixture_store import load_fixture_chunks
from app.rag import TrialMatchService

PROJECT_ROOT = BACKEND_DIR.parent

QUERIES = [
    {
        "query": "melanoma braf v600e inclusion criteria",
        "record_id": "tm-001"
    },
    {
        "query": "stage iii iv melanoma trial eligibility",
        "record_id": "tm-001"
    },
    {
        "query": "prior braf inhibitor six months exclusion",
        "record_id": "tm-002"
    },
    {
        "query": "discontinued for toxicity eligibility",
        "record_id": "tm-002"
    },
    {
        "query": "nsclc pd-l1 50 percent inclusion",
        "record_id": "tm-003"
    },
    {
        "query": "lung cancer pd-l1 assay eligibility",
        "record_id": "tm-003"
    },
    {
        "query": "active autoimmune disease exclusion",
        "record_id": "tm-004"
    },
    {
        "query": "systemic treatment two years exclusion",
        "record_id": "tm-004"
    },
    {
        "query": "her2 positive metastatic breast cancer",
        "record_id": "tm-005"
    },
    {
        "query": "measurable disease recist 1.1",
        "record_id": "tm-005"
    },
    {
        "query": "ecog performance status 0 or 1",
        "record_id": "tm-006"
    },
    {
        "query": "performance status screening eligibility",
        "record_id": "tm-006"
    },
    {
        "query": "msi high colorectal cancer prior line",
        "record_id": "tm-007"
    },
    {
        "query": "mismatch repair deficient eligibility",
        "record_id": "tm-007"
    },
    {
        "query": "absolute neutrophil count exclusion",
        "record_id": "tm-008"
    },
    {
        "query": "inadequate organ function lab criteria",
        "record_id": "tm-008"
    },
    {
        "query": "relapsed refractory cd19 b cell lymphoma",
        "record_id": "tm-009"
    },
    {
        "query": "two prior lines lymphoma eligibility",
        "record_id": "tm-009"
    },
    {
        "query": "metastatic castration resistant prostate cancer rising psa",
        "record_id": "tm-010"
    },
    {
        "query": "androgen deprivation psa progression",
        "record_id": "tm-010"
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
    service = TrialMatchService(load_fixture_chunks())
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
