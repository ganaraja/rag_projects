import json
import sys
from pathlib import Path

# Allow running as `python backend/evals/eval_pipeline.py` from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.fixture_store import load_fixture_chunks
from app.rag import OpenCasebookService

PROJECT_ROOT = BACKEND_DIR.parent

QUERIES = [
    {"query": "tenant refuses rent because heating is broken in Chicago", "case_id": "ill-heat-001"},
    {"query": "Illinois landlord broken heat notice opportunity to repair", "case_id": "ill-heat-002"},
    {"query": "breach of contract failure to repair leased premises Illinois", "case_id": "ill-contract-001"},
    {"query": "Illinois Supreme Court landlord tenant habitability retaliation", "case_id": "il-sc-001"},
    {"query": "Seventh Circuit housing unsafe heating due process", "case_id": "7th-001"},
    {"query": "New York rent withholding essential services persuasive law", "case_id": "ny-001"},
    {"query": "premises liability negligence duty breach Illinois", "case_id": "ill-premises-001"},
    {"query": "consumer deception damages Illinois retail", "case_id": "ill-consumer-001"},
    {"query": "child custody best interests Illinois", "case_id": "ill-family-001"},
    {"query": "lease rent repairs statutory habitability Illinois", "case_id": "ill-lease-001"},
    {"query": "broken heating landlord notice Chicago rent withholding", "case_id": "ill-heat-001"},
    {"query": "material breach warranty habitability reasonable notice", "case_id": "ill-heat-002"},
    {"query": "valid contract substantial performance damages Illinois", "case_id": "ill-contract-001"},
    {"query": "retaliatory eviction tenant habitability remedies", "case_id": "il-sc-001"},
    {"query": "federal housing conditions health Seventh Circuit", "case_id": "7th-001"},
    {"query": "New York Albany property habitability", "case_id": "ny-001"},
    {"query": "property owner reasonable care entrant notice", "case_id": "ill-premises-001"},
    {"query": "deceptive practice reasonable consumer damage Illinois", "case_id": "ill-consumer-001"},
    {"query": "custody safety needs ability to care best interests", "case_id": "ill-family-001"},
    {"query": "essential services rent abatement Illinois lease", "case_id": "ill-lease-001"},
]


def reciprocal_rank(results: list[dict], relevant_id: str) -> float:
    for rank, result in enumerate(results, start=1):
        if result["case_id"] == relevant_id:
            return 1.0 / rank
    return 0.0


def precision_at(results: list[dict], relevant_id: str, k: int) -> float:
    hits = sum(result["case_id"] == relevant_id for result in results[:k])
    return hits / k


def main():
    service = OpenCasebookService(load_fixture_chunks())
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

            relevant_id = item["case_id"]
            rank = reciprocal_rank(results, relevant_id)
            report[mode]["MRR"] += rank
            report[mode]["P@10"] += precision_at(results, relevant_id, 10)
            report[mode]["hits"] += int(any(result["case_id"] == relevant_id for result in results[:10]))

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
