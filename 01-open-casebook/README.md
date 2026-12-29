# Open Casebook MVP

A laptop-demoable legal precedent retrieval system with BM25, dense search, reciprocal rank fusion, reranking, grounded citations and an agentic LangGraph/MCP pipeline.

## Primitives

- React + TypeScript + Jest frontend
- FastAPI + pytest backend
- PostgreSQL metadata and ingestion state
- Qdrant dense retrieval
- LangGraph orchestration
- Optional OpenRouter provider (default hosted LLM)
- Optional Ollama provider
- Optional Google ADK/AWS Strands adapter boundaries
- MCP-style typed tool endpoints

## Start

```bash
make setup
make index
make demo
```

Open:

- Frontend: `http://localhost:5173`
- API: `http://localhost:8000/docs`
- PostgreSQL: `localhost:5432`
- Qdrant: `localhost:6333/dashboard`

## Commands

```bash
make setup       # Create Python environment and start PostgreSQL/Qdrant
make index       # Ingest fixture corpus and build candidate indexes
make demo        # Start FastAPI and React
make eval        # Run fixture retrieval evaluation
make test        # Run pytest and Jest
make lint        # Run backend lint
```

## LLM modes

The backend uses a single `LLMProvider` with this fallback order:

1. OpenRouter (`OPEN_CASEBOOK_OPENROUTER_API_KEY`)
2. Ollama (`OPEN_CASEBOOK_OLLAMA_ENABLED=true`)
3. Deterministic template fallback (always available)

Example OpenRouter setup:

```bash
cp .env.example .env
# Edit .env and set OPEN_CASEBOOK_OPENROUTER_API_KEY=sk-or-...
export OPEN_CASEBOOK_OPENROUTER_API_KEY="sk-or-..."
export OPEN_CASEBOOK_OPENROUTER_MODEL="google/gemini-2.0-flash-001"
```

Setting `OPEN_CASEBOOK_OPENROUTER_API_KEY` is enough to enable the provider; the
`_ENABLED` flag is optional. Never commit `.env` with API keys.

The UI shows which provider served each answer (`OpenRouter · <model>`,
`Ollama · <model>` or `Template fallback`), read from `trace.model_mode`.

### What OpenRouter does in this MVP

- **Planning**: rewrites the question into a focused search query and picks a route
  (`document`, `structured`, `graph`, `mixed`, `refuse`) using `response_format: json_object`.
- **Synthesis**: writes the grounded answer from the top retrieved cases.
- **Not** used for retrieval, ranking or citation verification — those stay deterministic.

If the key is missing, invalid, rate-limited or the response is malformed, the request
still succeeds via the next provider in the chain.

## Retrieval modes

| Mode       | Implementation                                                                                  |
| ---------- | ----------------------------------------------------------------------------------------------- |
| `bm25`     | `rank-bm25` over the fixture corpus (exact-citation baseline)                                   |
| `dense`    | Qdrant `query_points` over `open_casebook_chunks`, falling back to in-process cosine similarity |
| `hybrid`   | Reciprocal rank fusion (k=60) of BM25 and dense                                                 |
| `reranked` | Hybrid candidates rescored by relevance, lexical overlap, court authority and recency           |

The reranker is tuned on the fixture evaluation set and guarded by a regression test
(`reranked_mrr >= hybrid_mrr`). Latest fixture evaluation:

| Mode     | MRR    | P@10 | Hit rate |
| -------- | ------ | ---- | -------- |
| bm25     | 0.8796 | 0.1  | 1.0      |
| dense    | 0.8671 | 0.1  | 1.0      |
| hybrid   | 0.8838 | 0.1  | 1.0      |
| reranked | 0.8875 | 0.1  | 1.0      |

The index pipeline and the query path share `backend/app/embeddings.py`, so stored
vectors and query vectors are always comparable.

## Demo without external services

The backend has a fixture corpus and deterministic dense/BM25 fallback. It can answer
and verify citations when PostgreSQL, Qdrant or Ollama are unavailable. `GET /health/ready`
reports `qdrant: ready` when the collection is reachable and
`degraded-fixture-fallback` otherwise.

## Safety

This is a research prototype, not legal advice. Every answer should be verified against current authority and the full source opinion.
