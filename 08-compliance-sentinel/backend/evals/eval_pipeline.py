import json
import sys
from pathlib import Path

# Allow running as `python backend/evals/eval_pipeline.py` from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.fixture_store import load_fixture_chunks
from app.rag import ComplianceService

PROJECT_ROOT = BACKEND_DIR.parent

QUERIES = [
    {
        "query": "volcker rule proprietary trading covered fund",
        "record_id": "cs-001"
    },
    {
        "query": "banking entity ownership interest fund",
        "record_id": "cs-001"
    },
    {
        "query": "permitted activities market making underwriting hedging",
        "record_id": "cs-002"
    },
    {
        "query": "volcker permitted trading",
        "record_id": "cs-002"
    },
    {
        "query": "short sale definition regulation sho",
        "record_id": "cs-003"
    },
    {
        "query": "seller does not own borrowed delivery",
        "record_id": "cs-003"
    },
    {
        "query": "locate borrowable securities short sale order",
        "record_id": "cs-004"
    },
    {
        "query": "threshold security locate requirement",
        "record_id": "cs-004"
    },
    {
        "query": "beneficial ownership 25 percent legal entity",
        "record_id": "cs-005"
    },
    {
        "query": "customer due diligence ownership",
        "record_id": "cs-005"
    },
    {
        "query": "currency transaction report 10000",
        "record_id": "cs-006"
    },
    {
        "query": "ctr filing single business day",
        "record_id": "cs-006"
    },
    {
        "query": "occ safety and soundness examination",
        "record_id": "cs-007"
    },
    {
        "query": "capital adequacy asset quality national bank",
        "record_id": "cs-007"
    },
    {
        "query": "insider lending substantially same terms",
        "record_id": "cs-008"
    },
    {
        "query": "regulation o director credit",
        "record_id": "cs-008"
    },
    {
        "query": "material misstatement omission securities transaction",
        "record_id": "cs-009"
    },
    {
        "query": "rule 10b-5 anti fraud",
        "record_id": "cs-009"
    },
    {
        "query": "annual stress test capital plan",
        "record_id": "cs-010"
    },
    {
        "query": "enhanced prudential standards large bank",
        "record_id": "cs-010"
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
    service = ComplianceService(load_fixture_chunks())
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
