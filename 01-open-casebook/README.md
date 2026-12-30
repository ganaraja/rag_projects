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

## Project layout

Application code, tests, pipelines and evaluations are kept in separate folders so
the structure carries over to production and to the other capstone projects.

```text
01-open-casebook/
├── backend/
│   ├── app/                  # FastAPI application and domain logic
│   ├── pipeline/             # Ingestion / indexing jobs (index_pipeline.py)
│   ├── evals/                # Evaluation harness (eval_pipeline.py)
│   └── tests/                # pytest suite
├── frontend/
│   ├── src/                  # React application code only
│   └── tests/                # Jest tests, setup and mocks
├── data/fixtures/            # Committed fixture corpus
├── results/                  # Generated evaluation reports
├── start.sh / stop.sh        # Full stack lifecycle
└── Makefile
```

Rules:

- **No test files inside `frontend/src`.** Jest is configured with
  `roots: ["<rootDir>/tests"]`, so a stray `*.test.tsx` in `src` is not picked up.
- **No pipeline or eval scripts inside `backend/app`.** `app` is the importable
  application package; `pipeline` and `evals` are runnable entry points.
- `backend/pipeline` and `backend/evals` bootstrap `sys.path` themselves, so they
  run as `python backend/pipeline/index_pipeline.py` from the project root.

## Start

The simplest way to run everything:

```bash
./start.sh        # PostgreSQL + Qdrant + Ollama + index + FastAPI + Vite
./stop.sh         # Tear everything down cleanly
```

`start.sh` is idempotent — re-running it leaves already-running components alone.
`stop.sh` stops the servers, removes the containers (volumes preserved) and verifies
the ports are free, so the next `./start.sh` comes up cleanly.

Open:

- Frontend: `http://localhost:5173`
- API: `http://localhost:8000/docs`
- PostgreSQL: `localhost:5432`
- Qdrant: `localhost:6333/dashboard`

Logs from the last run are in `.run/{backend,frontend,ollama}.log`.

### Manual start

```bash
make setup
make index
make demo
```

## Commands

```bash
./start.sh       # Bring up the whole stack
./stop.sh        # Tear down the whole stack
make setup       # Create Python environment and start PostgreSQL/Qdrant
make index       # Ingest fixture corpus and build candidate indexes
make demo        # Start FastAPI and React
make eval        # Run fixture retrieval evaluation
make test        # Run pytest and Jest
make lint        # Run backend lint
```

Direct invocations:

```bash
uv run python backend/pipeline/index_pipeline.py   # index
uv run python backend/evals/eval_pipeline.py       # evaluate
uv run pytest backend/tests                        # backend tests
cd frontend && npm test                            # frontend tests
```

## LLM modes

The backend uses a single `LLMProvider` with this fallback order:

1. OpenRouter (`OPEN_CASEBOOK_OPENROUTER_API_KEY`)
2. Ollama (`OPEN_CASEBOOK_OLLAMA_ENABLED=true`)
3. Deterministic template fallback (always available)

**The default laptop demo runs on Ollama** — no API key required.

### Ollama (default)

```bash
ollama pull qwen3.8:27b          # or use any model you already have
cp .env.example .env             # .env.example already sets OLLAMA_ENABLED=true
```

`.env.example` defaults to `qwen3.8:27b`. On an M5 with 128 GB RAM this model gives
markedly better planning and synthesis than a 4B model, at roughly 20 s per call
(~40 s for a full search: plan + synthesis). If you want a faster demo, set
`OPEN_CASEBOOK_OLLAMA_MODEL` to a smaller model and lower the timeouts.

| Model              | Plan latency | Synthesis latency | Quality                                                                             |
| ------------------ | ------------ | ----------------- | ----------------------------------------------------------------------------------- |
| `qwen3.8:27b`      | ~19 s        | ~22 s             | Correct route, grounded answer, correct binding/persuasive analysis                 |
| `Qwen:latest` (4B) | ~2 s         | ~7 s              | Mis-routed a valid question to `refuse`; echoed the case list and mangled citations |

Timeouts are configurable because model size varies widely:

```bash
OPEN_CASEBOOK_OLLAMA_PLAN_TIMEOUT=90
OPEN_CASEBOOK_OLLAMA_SYNTHESIS_TIMEOUT=120
```

### OpenRouter (optional hosted provider)

```bash
export OPEN_CASEBOOK_OPENROUTER_API_KEY="sk-or-..."
export OPEN_CASEBOOK_OPENROUTER_MODEL="google/gemini-2.0-flash-001"
```

Setting `OPEN_CASEBOOK_OPENROUTER_API_KEY` is enough to enable the provider; the
`_ENABLED` flag is optional. Never commit `.env` with API keys.

The UI shows which provider served each answer (`OpenRouter · <model>`,
`Ollama · <model>` or `Template fallback`), read from `trace.model_mode`.

### What the LLM does in this MVP

- **Planning**: rewrites the question into a focused search query and picks a route
  (`document`, `structured`, `graph`, `mixed`, `refuse`) using `response_format: json_object`.
- **Synthesis**: writes the grounded answer from the top retrieved cases.
- **Not** used for retrieval, ranking or citation verification — those stay deterministic.

If the provider is missing, slow, rate-limited or returns malformed output, the request
still succeeds via the next provider in the chain.

### Citation gate

A model answer is displayed only if it names at least one retrieved case. Matching
normalises markdown emphasis and whitespace (`*Case v. Name*, 2019 IL 123456` counts),
because models routinely italicise case names. Otherwise the deterministic grounded
template answer is used.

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
