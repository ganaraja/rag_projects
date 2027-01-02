import json
import uuid
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .agent_graph import OpenCasebookAgent
from .fixture_store import load_fixture_chunks
from .rag import OpenCasebookService
from .schemas import SearchRequest, SearchResponse
from .vector_store import QdrantVectorStore

app = FastAPI(title="Open Casebook", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

chunks = load_fixture_chunks()
vector_store = QdrantVectorStore()
rag_service = OpenCasebookService(chunks, vector_store=vector_store)
agent = OpenCasebookAgent(rag_service)


@app.get("/health/live")
def live():
    return {"status": "alive"}


@app.get("/health/ready")
def ready():
    qdrant_ok = vector_store.available
    return {
        "status": "ready" if qdrant_ok else "degraded",
        "chunks": len(rag_service.corpus.chunks),
        "postgres": "configured",
        "qdrant": "ready" if qdrant_ok else "degraded-fixture-fallback",
        "cache": rag_service.cache.stats(),
    }


@app.post("/api/v1/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    request_id = str(uuid.uuid4())
    state = await agent.run(
        request_id,
        request.question,
        request.modes,
        offset=request.offset,
        limit=request.max_results,
        generate_answer=request.generate_answer,
    )

    guardrail = {
        "allowed": state.get("guardrail_allowed", False),
        "reason": state.get("plan", {}).get("reason"),
    }
    modes = state.get("evidence", [])
    return SearchResponse(
        request_id=request_id,
        guardrail=guardrail,
        answer=state.get("answer"),
        citations=state.get("citations", []),
        modes=modes,
        trace={
            "model_mode": state.get("plan", {}).get("model_mode", "template-only"),
            "route": state.get("plan", {}).get("route", "mixed"),
            "safety_status": state.get("safety_status", "review"),
            "mode_count": len(modes),
            "offset": request.offset,
            "page_size": request.max_results,
            "cache": state.get("cache", "disabled"),
        },
    )


@app.get("/api/v1/cases/{case_id}")
def case_detail(case_id: str):
    for chunk in rag_service.corpus.chunks:
        if chunk["case_id"] == case_id:
            return chunk
    return {"detail": "Case not found"}


# MCP-style typed tool endpoints. MCP transports can proxy these without exposing arbitrary SQL.
@app.post("/mcp/tools/bm25.search")
def mcp_bm25(payload: dict):
    limit = max(1, min(int(payload.get("limit", 10)), 50))
    query = str(payload.get("query", ""))
    return {"tool": "bm25.search", "results": rag_service.corpus.bm25_search(query, limit)}


@app.post("/mcp/tools/qdrant.search")
def mcp_dense(payload: dict):
    limit = max(1, min(int(payload.get("limit", 10)), 50))
    query = str(payload.get("query", ""))
    return {"tool": "qdrant.search", "results": rag_service.corpus.dense_search(query, limit)}


@app.post("/mcp/tools/citation.verify")
def mcp_citation_verify(payload: dict):
    citations = payload.get("citations", [])
    known = {chunk["citation"] for chunk in rag_service.corpus.chunks}
    return {
        "tool": "citation.verify",
        "valid": [citation for citation in citations if citation in known],
        "invalid": [citation for citation in citations if citation not in known],
    }


@app.get("/api/v1/evaluation/latest")
def evaluation_latest():
    # Serve the report written by `make eval` so the UI/evaluator sees real
    # per-mode metrics instead of placeholders. 404-equivalent shape is returned
    # when the report has not been generated yet.
    report_path = Path(__file__).resolve().parents[2] / "results" / "evaluation.json"
    if not report_path.exists():
        return {
            "status": "missing",
            "metrics": None,
            "message": "Run make eval to generate results/evaluation.json.",
        }
    report = json.loads(report_path.read_text(encoding="utf-8"))
    return {
        "status": "available",
        "metrics": report,
        "best_mode": max(report, key=lambda mode: report[mode]["MRR"]),
        "message": "Fixture evaluation; see results/evaluation.json.",
    }
