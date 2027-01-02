# Open Casebook — Reusable Prompts and Implementation Learnings

## Prompt 1 — Initial project extraction

Create one requirements.md for each capstone project in the PDF. Start with the first project. Do not proceed to the remaining projects until the first requirements.md is approved.

## Prompt 2 — First-project approval

Proceed doing for the rest of the capstone projects.

## Prompt 3 — Implementation plan

Create a `/Plan for the first project 01-open-casebook.`

## Prompt 4 — Architecture design

Create a `design.md` for project 01. Address the MVP, React frontend, FastAPI backend, Jest, pytest, continuous ingestion, PostgreSQL, Qdrant and an extensible production architecture.

## Prompt 5 — PostgreSQL preference

I do not want SQLite. Use PostgreSQL. People assessing the project do not favor SQLite.

## Prompt 6 — Qdrant preference

Use Qdrant instead of FAISS. Update PostgreSQL and Qdrant in every project requirements.md. Remove SQLite and FAISS.

## Prompt 7 — Design all projects

Extend the Open Casebook design conventions to all other projects and create a `design.md` for each project.

## Prompt 8 — Agent frameworks

Update requirements and design documents to include LangGraph, AWS Strands Agents and Google ADK. Assess each framework by use case and explain why LangGraph plus specialist adapters is the best fit. Include MCP and A2A where appropriate.

## Prompt 9 — A2A clarification

Did you use a multi-agent-to-agent concept and the A2A protocol?

## Prompt 10 — Production quality

Add future production enhancements for scalability, performance, reliability, security, maintainability, observability, FinOps, governance, usability and disaster recovery.

## Prompt 11 — Queue reassessment

Thoroughly assess Kafka versus RabbitMQ for every project. Update requirements.md and design.md with project-specific queue decisions and Mermaid diagrams.

## Prompt 12 — MVP agent exploration

Explore multi-agent work for the MVP using LangGraph, Strands, Google ADK and Ollama. Update requirements and design documents with runnable agentic MVP architecture.

## Prompt 13 — Implement project 01

Implement the first project, 01-open-casebook. Record all learnings during implementation and reuse them across other projects.

Move all prompts into this prompts.md so they can be reused instead of reinventing them.

## Prompt 14 — Implementation work prompt

Design and implement a complete MVP for project 01-open-casebook with:

- React and TypeScript frontend.
- Jest and React Testing Library test suites.
- FastAPI backend.
- pytest unit and integration test suites.
- PostgreSQL for metadata and ingestion state.
- Qdrant for dense retrieval.
- BM25 for sparse retrieval.
- Reciprocal Rank Fusion and cross-encoder reranking.
- LangGraph orchestration with MCP-style tool boundaries.
- Optional Ollama provider and a deterministic no-model fallback.
- Optional Google ADK and AWS Strands adapters at framework boundaries.
- Continuous ingestion with snapshots, idempotency and atomic index promotion.
- Structure-aware legal chunking and authority-aware ranking.
- Guardrails, citation verification and grounded answer cards.
- Evaluation for 20 fixture queries and fixture reports.
- Docker Compose for PostgreSQL and Qdrant.
- `make setup`, `make index`, `make demo`, `make eval` and `make test` commands.

Do not implement broad GraphRAG or derivative artifact behavior unless a clear MVP requirement requires it. Keep legal advice and legal conclusions out of generated answers.

## Prompt 15 — OpenRouter provider extension

Proceed with OpenRouter as the default optional hosted LLM provider alongside Ollama and template fallback.

Add to the unified provider: OpenRouter first, Ollama second, deterministic template last. Configure via `OPEN_CASEBOOK_OPENROUTER_API_KEY`, `_MODEL` and `_BASE_URL`; send `Authorization`, `HTTP-Referer` and `X-Title`; request `response_format: json_object` for planning. Never raise on failure — fall through to the next provider. Show the serving provider in the API trace as `model_mode`.

## Prompt 16 — Documentation and validation pass

Finish the MVP: add `.env.example`, document the LLM modes and retrieval metrics in the README, record learnings, add tests for provider fallback and vector-store degradation, wire Qdrant into the live search path, and make `make test` and `make lint` cover both backend and frontend.

## Prompt 17 — Repository layout segregation (standing convention)

Segregate by role so the layout is a production template and carries over to the other 16 projects without re-prompting:

```text
<project>/
├── backend/
│   ├── app/          # importable application package (API, domain, adapters)
│   ├── pipeline/     # ingestion / indexing entry points
│   ├── evals/        # evaluation harness and datasets
│   └── tests/        # pytest suite
├── frontend/
│   ├── src/          # application code ONLY
│   └── tests/        # Jest tests, setup files and mocks
├── data/fixtures/
├── results/
├── start.sh / stop.sh
└── Makefile
```

- Frontend tests must never live in `src/`. Configure Jest with `roots: ["<rootDir>/tests"]`, point `setupFilesAfterEnv` and `moduleNameMapper` at `tests/`, and import the app as `../src/App`.
- Add `"tests"` to `tsconfig.json` `include` so tests are type-checked, but keep `vite build` pointed at `src`.
- Pipeline and eval scripts must never live in `backend/app/`. They bootstrap `sys.path` themselves (`Path(__file__).resolve().parents[1]`) and resolve output paths from `__file__`, not cwd.
- Update every reference when moving a file: `Makefile`, `start.sh`, tests, docstrings.

## Prompt 18 — Pagination

Add offset pagination to the search API and UI:

- Keep `max_results` as the page size and add `offset` (`ge=0`, `le=10_000`).
- Return per-mode `total`, `offset`, `page_size` and exact `has_more`; retrieve one sentinel row beyond the page.
- Make ranking deterministic before slicing so pages never overlap or shift between requests.
- Compose the answer and citations from the top of the ranking, regardless of the displayed page.
- Let each retrieval mode page independently using a single-mode request with `generate_answer: false`; skip LLM synthesis and preserve the current answer and other columns.
- Offer page-size selection and show pagers only where another page exists.

## Prompt 19 — Filter visible results

- Add one toolbar filter shared by all columns; search case-insensitively across citation, court, jurisdiction, date, section type and text on the current page.
- Reset page cursors when the filter changes, report the hidden-row count, and show an explicit empty state.
- Do not add a separate search box to every column.

## Prompt 20 — LRU caching with freshness

- Add an LRU cache with a TTL backstop for deterministic retrieval results.
- Include the corpus fingerprint, normalized query, modes, offset and page size in the cache key.
- Fingerprint the fixture corpus using file size and `mtime_ns`; disable caching when a fingerprint cannot be read.
- On corpus changes, refresh the corpus and BM25 index in place before cache lookup, then invalidate old entries so newly indexed cases are visible.
- On reload failure, keep the last good snapshot, log the error, and bypass cache until refresh succeeds.
- Copy values at cache boundaries; expose cache statistics on `/health/ready` and the cache state in the search trace.
- Pin planning to temperature zero and sort all ties by a stable chunk identifier before enabling caching.

## Prompt 21 — Propagate pagination and caching to all projects

Transfer these implementation requirements and lessons into each project's `LEARNINGS.md` and `prompts.md`. Implement the API contract, deterministic ranking, corpus refresh/cache behavior, per-mode UI pagination, shared filter and focused tests in every project still missing them. Keep project-specific fields, labels, ports and environment prefixes local; keep project-independent cache logic and styles identical.

## Implementation learnings

1. Keep the corpus and indexes outside source control. Commit scripts and fixture metadata, not bulk legal data.
2. Make PostgreSQL the authoritative metadata store even for a laptop MVP.
3. Use a Pydantic configuration model and environment variables for ports, models and source paths.
4. Keep BM25 as a deterministic baseline and Qdrant as a replaceable dense-vector adapter.
5. Make ingestion idempotent by source ID and source hash.
6. Never promote a candidate index until chunk, citation and smoke-test validation pass.
7. Keep the LangGraph graph small: guardrail -> plan -> retrieve -> rerank -> verify -> response.
8. Ollama is optional; templates and verified retrieved evidence must work without it.
9. MCP tool schemas and JSON responses should be typed and testable independently of the LLM.
10. Google ADK and Strands remain production adapters behind interfaces, not mandatory MVP dependencies.
11. Citation verification belongs in the backend and must be enforced again before React rendering.
12. Authority ranking must be explainable and separate from semantic relevance scores.
13. Jest and pytest tests should cover degraded modes, malformed model output and unavailable dependencies.
14. RabbitMQ is the initial production task broker for this project. Kafka is only useful for replayable corpus-event fan-out.
15. The index pipeline and query path must share one embedding module; divergent tokenizers make stored and query vectors incomparable without raising any error.
16. Tune reranker weights by grid search against the eval queries, scale authority and recency boosts by relevance, and add a regression test asserting `reranked_mrr >= hybrid_mrr`.
17. An optional-service adapter must degrade silently to a local fallback and report degraded state through the health endpoint rather than failing the request.
18. Pin vector-store client and server versions together; upgrading Qdrant panics on a volume written by an older line, so drop the volume and re-index.
19. The `qdrant/qdrant` image has no `wget`/`curl`; healthcheck over bash `/dev/tcp` instead.
20. Mock `httpx.AsyncClient` through `httpx.MockTransport` while capturing the real class at import time, otherwise a factory that builds a real client recurses.
21. LLM prose is displayed only if it names a retrieved citation; otherwise fall back to the deterministic grounded answer.
22. Relax linter rules that conflict with deliberate degradation (`BLE001`, `S110`) in config rather than scattering `# noqa`.
23. The citation gate is load-bearing: a hosted model frequently cites a case it recalls rather than one that was retrieved, so an answer must name a retrieved citation or be replaced by the deterministic template answer.
24. Surface `trace.model_mode` in the UI so a demo can show which provider served the answer; keep the label mapping in one helper and test both branches.
25. Test the agent with a stub LLM that records calls: plan rewrite is used for retrieval, a citation-bearing answer is accepted, an unretrieved citation is rejected, and a refused question never calls the model.
26. Normalise markdown and whitespace before the citation gate; models italicise case names and exact matching rejects grounded answers.
27. Pick the local model empirically: a 27B model routed and synthesised correctly where a 4B model returned `refuse` and mangled citations. Make Ollama timeouts configurable (~20 s per call for 27B).
28. Force the deterministic provider in `backend/tests/conftest.py` so a local `.env` with Ollama enabled does not slow the test suite to ~40 s per API test.
29. Provide `start.sh`/`stop.sh` that manage the whole stack (Docker, Ollama, index, backend, frontend). Make start idempotent, record PIDs in `.run/`, and have stop kill both the recorded PID and anything still listening on the port.
30. Only stop Ollama if the script started it (sentinel file); leave a pre-existing daemon alone. Verify ports are free at the end of stop and exit non-zero if not.
31. Segregate by role: `backend/{app,pipeline,evals,tests}` and `frontend/{src,tests}`. Tests never sit beside application code; pipeline/eval scripts never sit inside the importable `app` package. Apply this to every project without being asked again.
32. A moved script is no longer a sibling of `app`, so it must insert `backend/` into `sys.path` before importing. Do not add `# noqa: E402` — it is not enabled and trips `RUF100`.
33. Resolve generated output paths from `__file__` (`PROJECT_ROOT / "results"`), not from the current working directory.
