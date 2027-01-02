import json
import sys
from pathlib import Path

# Allow running as `python backend/evals/eval_pipeline.py` from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.fixture_store import load_fixture_chunks
from app.rag import ProcurementService

PROJECT_ROOT = BACKEND_DIR.parent

QUERIES = [
    {
        "query": "firm fixed price it services option years",
        "record_id": "pa-001"
    },
    {
        "query": "contract award naics 541512",
        "record_id": "pa-001"
    },
    {
        "query": "modification obligates funds extends period",
        "record_id": "pa-002"
    },
    {
        "query": "contract modification p00001",
        "record_id": "pa-002"
    },
    {
        "query": "tradeoff process lowest priced offeror",
        "record_id": "pa-003"
    },
    {
        "query": "far 15.101-1 evaluation",
        "record_id": "pa-003"
    },
    {
        "query": "lowest price technically acceptable lpta",
        "record_id": "pa-004"
    },
    {
        "query": "far 15.101-2 award",
        "record_id": "pa-004"
    },
    {
        "query": "sole source only one responsible source",
        "record_id": "pa-005"
    },
    {
        "query": "far 6.302-1 justification",
        "record_id": "pa-005"
    },
    {
        "query": "sam registration active uei small business",
        "record_id": "pa-006"
    },
    {
        "query": "entity registration sam gov",
        "record_id": "pa-006"
    },
    {
        "query": "construction award 18.4 million 24 months",
        "record_id": "pa-007"
    },
    {
        "query": "contract award naics 236220",
        "record_id": "pa-007"
    },
    {
        "query": "gao sustained protest past performance documentation",
        "record_id": "pa-008"
    },
    {
        "query": "bid protest evaluation failure",
        "record_id": "pa-008"
    },
    {
        "query": "limitations on subcontracting 50 percent",
        "record_id": "pa-009"
    },
    {
        "query": "small business perform own employees",
        "record_id": "pa-009"
    },
    {
        "query": "time and materials cybersecurity ceiling 5.2 million",
        "record_id": "pa-010"
    },
    {
        "query": "contract award naics 541519",
        "record_id": "pa-010"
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
    service = ProcurementService(load_fixture_chunks())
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
