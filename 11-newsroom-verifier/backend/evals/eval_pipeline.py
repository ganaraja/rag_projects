import json
import sys
from pathlib import Path

# Allow running as `python backend/evals/eval_pipeline.py` from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.fixture_store import load_fixture_chunks
from app.rag import NewsroomService

PROJECT_ROOT = BACKEND_DIR.parent

QUERIES = [
    {
        "query": "senate vote infrastructure bill 69 30",
        "record_id": "nv-001"
    },
    {
        "query": "senator smith voting record infrastructure",
        "record_id": "nv-001"
    },
    {
        "query": "infrastructure amendment failed 48 51",
        "record_id": "nv-002"
    },
    {
        "query": "senator smith amendment vote",
        "record_id": "nv-002"
    },
    {
        "query": "committee receipts disbursements quarterly",
        "record_id": "nv-003"
    },
    {
        "query": "fec campaign finance disclosure",
        "record_id": "nv-003"
    },
    {
        "query": "individual contributions percentage receipts",
        "record_id": "nv-004"
    },
    {
        "query": "fec first quarter contributions",
        "record_id": "nv-004"
    },
    {
        "query": "median household income 74580",
        "record_id": "nv-005"
    },
    {
        "query": "census income decline real terms",
        "record_id": "nv-005"
    },
    {
        "query": "poverty rate 11.5 percent 2022",
        "record_id": "nv-006"
    },
    {
        "query": "census poverty 37.9 million",
        "record_id": "nv-006"
    },
    {
        "query": "proposed rule public comment 60 days",
        "record_id": "nv-007"
    },
    {
        "query": "federal register notice comment period",
        "record_id": "nv-007"
    },
    {
        "query": "hr 1234 passed house referred senate",
        "record_id": "nv-008"
    },
    {
        "query": "bill status committee finance",
        "record_id": "nv-008"
    },
    {
        "query": "s 567 cosponsors senator smith",
        "record_id": "nv-009"
    },
    {
        "query": "bill introduced july 2023 cosponsors",
        "record_id": "nv-009"
    },
    {
        "query": "final rule effective 30 days covered entities",
        "record_id": "nv-010"
    },
    {
        "query": "federal register final rule effective date",
        "record_id": "nv-010"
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
    service = NewsroomService(load_fixture_chunks())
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
