import json
import sys
from pathlib import Path

# Allow running as `python backend/evals/eval_pipeline.py` from the project root.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.fixture_store import load_fixture_chunks
from app.rag import CurriculumService

PROJECT_ROOT = BACKEND_DIR.parent

QUERIES = [
    {
        "query": "scaled dot product attention softmax",
        "record_id": "cw-001"
    },
    {
        "query": "self attention queries keys values",
        "record_id": "cw-001"
    },
    {
        "query": "multi head attention subspaces concatenate",
        "record_id": "cw-002"
    },
    {
        "query": "h attention heads projection",
        "record_id": "cw-002"
    },
    {
        "query": "sinusoidal positional encoding order information",
        "record_id": "cw-003"
    },
    {
        "query": "attention permutation invariant position",
        "record_id": "cw-003"
    },
    {
        "query": "backpropagation chain rule gradients",
        "record_id": "cw-004"
    },
    {
        "query": "loss gradient each parameter",
        "record_id": "cw-004"
    },
    {
        "query": "gradient descent negative gradient learning rate",
        "record_id": "cw-005"
    },
    {
        "query": "parameter update optimization",
        "record_id": "cw-005"
    },
    {
        "query": "encoder decoder autoregressive generation",
        "record_id": "cw-006"
    },
    {
        "query": "transformer encoder input sequence",
        "record_id": "cw-006"
    },
    {
        "query": "residual connection layer normalization sublayer",
        "record_id": "cw-007"
    },
    {
        "query": "transformer sublayer normalization",
        "record_id": "cw-007"
    },
    {
        "query": "vision transformer image patches tokens",
        "record_id": "cw-008"
    },
    {
        "query": "patch self attention image",
        "record_id": "cw-008"
    },
    {
        "query": "masked language model next sentence prediction",
        "record_id": "cw-009"
    },
    {
        "query": "bert pretraining objective",
        "record_id": "cw-009"
    },
    {
        "query": "175 billion parameter autoregressive model",
        "record_id": "cw-010"
    },
    {
        "query": "few shot language model evaluation",
        "record_id": "cw-010"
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
    service = CurriculumService(load_fixture_chunks())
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
