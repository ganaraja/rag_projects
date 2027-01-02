# Open Casebook — Implementation Learnings

## Architecture

- PostgreSQL is the authoritative metadata store. A local Docker instance is acceptable for the MVP, but the application should not depend on SQLite.
- Qdrant is the vector store and is isolated behind a retriever adapter.
- BM25 remains useful as a deterministic fallback and exact-citation baseline.
- The MVP does not need a full external LLM to demonstrate the retrieval pipeline.
- LangGraph can be kept as an explicit orchestration runtime while the core retriever remains deterministic.

## Repository layout convention (apply to all 17 projects)

Segregate by role so the layout is a production template, not a demo shortcut.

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
├── data/fixtures/    # committed fixture corpus
├── results/          # generated evaluation reports
├── start.sh / stop.sh
└── Makefile
```

- **Frontend tests never live in `src/`.** Move `*.test.tsx`, `setupTests.ts` and
  `styleMock.cjs` into `frontend/tests/`. Configure Jest with
  `roots: ["<rootDir>/tests"]` and `testMatch`, and point `setupFilesAfterEnv` and
  `moduleNameMapper` at the new paths. Test imports become `../src/App`.
- Add `"tests"` to `tsconfig.json` `include` so tests are still type-checked, but
  keep `vite build` pointed at `src` so tests never ship in the bundle.
- **Pipeline and eval scripts never live in `backend/app/`.** `app` is the
  importable package; `pipeline/` and `evals/` are runnable entry points.
- A script in `backend/pipeline/` or `backend/evals/` is no longer a sibling of
  `app`, so it must bootstrap `sys.path` before importing:
  `BACKEND_DIR = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(BACKEND_DIR))`.
  Do not add `# noqa: E402` — `E402` is not enabled in this ruff config and the
  directive trips `RUF100`.
- Resolve output paths from `__file__` (`PROJECT_ROOT / "results"`), not from the
  current working directory, so the script works from any cwd.
- Update every reference when moving a file: `Makefile`, `start.sh`, tests that
  import the module (`from evals.eval_pipeline import ...`), and docstrings.

## Implementation facts

- Fixture source data should be committed as small JSON, while bulk opinions remain generated/downloaded artifacts.
- Hash-based deterministic vectors are useful for offline smoke tests, but a real semantic model should replace or complement them before a production-quality result.
- SQLAlchemy async mode requires the `sqlalchemy[asyncio]` extra because `greenlet` is not an unconditional dependency.
- Pin the Qdrant Python client to the deployed server major/minor line. The 1.21 client with a 1.13 server produces compatibility warnings.
- Qdrant cannot read a storage volume written by an older server line: upgrading v1.13.6 to v1.21.0 panicked with `Failed to (de)serialize from/to json`. Drop the volume (`docker volume rm <project>_open_casebook_qdrant`) and re-index when bumping the image.
- The `qdrant/qdrant` image ships neither `wget` nor `curl`, so the common `wget -qO- http://localhost:6333/healthz` healthcheck silently fails and the container never reports healthy. Probe with bash `/dev/tcp`: `bash -c 'exec 3<>/dev/tcp/127.0.0.1/6333 && printf "GET /healthz HTTP/1.0\r\nHost: localhost\r\n\r\n" >&3 && grep -q passed <&3'`.
- `recreate_collection` is deprecated in qdrant-client 1.21; use `collection_exists` + `delete_collection` + `create_collection`.
- The index pipeline and the query path must share ONE embedding function (`backend/app/embeddings.py`). When each module had its own hash-vector helper the tokenizer differed (`[A-Za-z0-9]+` vs the `(?:[-']...)` variant), so stored vectors and query vectors were not comparable and Qdrant similarity was meaningless even though nothing visibly errored.
- A vector store adapter should degrade silently: `available` False, `search` returning `[]`, and the caller falling back to in-process cosine similarity. Health endpoints should report the degraded state rather than failing.
- Prefer a unified `LLMProvider` with priority order OpenRouter -> Ollama -> deterministic template fallback. OpenRouter requires `Authorization`, `HTTP-Referer` and `X-Title` headers and supports `response_format: json_object` for typed planning.
- LLM synthesis output must be checked against retrieved citations before display; otherwise fall back to the grounded template answer. In practice the model often cites a case it "remembers" rather than one that was retrieved, so the gate is load-bearing, not defensive.
- The citation gate must normalise markdown and whitespace before comparing. Models write `*Chicago Property Trust v. Bell*, 2019 IL 123456`; exact substring matching rejected a perfectly grounded 27B answer. Strip markdown emphasis and collapse whitespace on both sides (`backend/app/citations.py`).
- Model choice matters more than prompt tuning for small local models. On the same prompt, `qwen3.8:27b` returned a correct route and a grounded answer with proper binding/persuasive analysis, while a 4B model returned `route: "refuse"` for a valid question and echoed the case list with mangled citations.
- Ollama timeouts must be configurable and generous: a 27B model on an M5 takes ~19 s to plan and ~22 s to synthesise (~40 s per search). The original 6 s/12 s timeouts silently degraded every request to the template path.
- Force the deterministic provider in `backend/tests/conftest.py`. `Settings` reads `.env` at import time, so a developer with Ollama enabled locally would otherwise make every API test wait ~40 s.
- `uv run` resolves the project from the current directory. When a script or tool runs from a different cwd, use `uv run --directory <project>` or the venv binary is not found (`Failed to spawn: uvicorn`).
- A start script must record the PID of the process it spawns, but `uv run`/`npm` wrappers fork a child that actually holds the port. `stop.sh` therefore kills both the recorded PID and anything still listening on the port (`lsof -tiTCP:<port> -sTCP:LISTEN`), otherwise the next start fails with "address already in use".
- Only stop Ollama if the script started it. Mark that with a sentinel file (`.run/ollama-started`) so a user's pre-existing Ollama daemon is left alone.
- `docker compose up -d --wait` blocks until healthchecks pass, which removes the need for a manual sleep before indexing.
- Verify teardown by asserting the ports are free at the end of `stop.sh` and exiting non-zero if not; a silent leftover process is the main cause of a broken next start.
- Surface the serving provider in the UI (`model_mode` from the API trace) so a demo can show OpenRouter vs Ollama vs template without reading logs. Keep the label mapping in one helper and test both branches.
- Test the agent with a stub LLM that records calls: assert the plan rewrite is used for retrieval, that a citation-bearing answer is accepted, that an unretrieved citation is rejected, and that a refused question never calls the model at all.
- The reranker must normalize hybrid scores before adding lexical overlap and authority boosts. Adding fixed boosts to tiny RRF scores causes authority to dominate relevance and lowers MRR. Tune weights empirically (grid search over the eval queries) and keep authority/relevance **scaled by relevance**; a fixed additive boost lets a weak match outrank a strong one, and a recency term large enough to reorder close matches also costs MRR.
- Add a regression test asserting `reranked_mrr >= hybrid_mrr` so a future weight tweak cannot silently reintroduce the regression.
- Do not add `"openrouter"` to the UI-facing `model_mode` literal without extending the TypeScript/Pydantic types; keep string values in API trace and validate in UI.
- Citation verification must exist in both the agent and API; UI-only verification is insufficient.
- Authority labels should be derived from court and jurisdiction metadata, not generated by the language model.
- LangGraph package availability should be a fallback condition in the application; the fallback graph must preserve the same state and output contract.
- Ollama failures must degrade to template output instead of blocking retrieval.
- PostgreSQL and Qdrant startup failures must be separated from application startup so fixture demo mode remains usable.
- `ruff`'s `BLE001` (blind `except Exception`) and `S110` (`try/except/pass`) fight the deliberate degradation paths. Disable them in `[tool.ruff.lint] ignore` with a comment rather than scattering `# noqa` (which then trips `RUF100` when the rule is already ignored).
- Add a repo-root `.gitignore` before the first commit: the workspace had none, so `git add .` would have staged 8,291 files including `.venv/`, `node_modules/` and `__pycache__/`. Ignore `.env` but keep `!.env.example` so the config template stays tracked.
- `results/evaluation.json` is a small metrics report (not bulk data) and is served by `/api/v1/evaluation/latest`, so it stays tracked; ignore only `*.log` and `*.tsbuildinfo`.

## Pagination and result-set navigation

- Keep `max_results` as the page size and add `offset` separately (`ge=0`, `le=10_000`).
- Fetch `offset + page_size + 1` results so `has_more` is exact, including on a full final page.
- Break ranking ties by stable `chunk_id` in every retrieval mode before paging.
- Slice the stable ranked results for the requested page; do not re-query each page with a different ranking limit.
- Compose answers and citations from the top of the ranking, regardless of the requested offset.
- Return `total`, `offset`, `page_size` and `has_more` for each mode. When based on the fetched window, `total` is an upper bound, not a corpus-wide count.
- Let a user select a page size and page each retrieval column independently. Fetch only the selected mode with answer generation disabled, skip LLM synthesis for that request, and preserve the answer and citations already displayed.
- Use one toolbar filter over the current page for citation, court, jurisdiction, date, section type and text. Reset page cursors when the filter changes, report hidden rows, and show an explicit empty state.

## Caching and corpus freshness

- Cache retrieval only after ranking and query planning are deterministic. Pin planning temperature to zero and use stable tie-breaking.
- Use an LRU cache with a TTL backstop. Key results by corpus fingerprint, query, modes, offset and page size.
- Fingerprint the fixture corpus using file size and `mtime_ns`; disable caching when the fingerprint cannot be read.
- Refresh the corpus before cache lookup. On fingerprint change, reload and rebuild the corpus and BM25 index in place, then invalidate the cache so newly indexed cases can appear immediately.
- If a reload fails, keep the last good corpus snapshot, log the failure, and bypass cache until the current corpus can be loaded.
- Copy values on cache insertion and retrieval so request-level mutation cannot contaminate later hits.
- Expose cache statistics from `/health/ready` and a hit/miss/disabled marker in the search trace.

## Testing

- Unit tests should exercise BM25, dense fallback, RRF, reranking, guardrails, citation verification, page boundaries and cache freshness.
- API tests should verify blocked requests and missing citations.
- React tests should cover loading, success, API failure, guardrail states, independent mode paging, page-size selection and filtering.
- Mock `httpx.AsyncClient` at the module attribute (`app.llm_provider.httpx.AsyncClient`) with an `httpx.MockTransport` handler. Capturing `REAL_ASYNC_CLIENT = httpx.AsyncClient` at import time is required, otherwise a mock factory that itself constructs `httpx.AsyncClient` recurses forever.
- Test provider fallback paths explicitly: HTTP 500, malformed JSON, and empty case list.
- Stub the vector store with a fake that records calls to prove the adapter is actually consulted, and separately assert the local fallback when it returns nothing.
- Evaluation should not tune toward fixture-only behavior; report per-mode metrics and failure cases.

## Reuse across projects

- Copy the provider-neutral model and agent interfaces.
- Copy the MCP tool contract style: typed input, typed output and source/index metadata.
- Copy the LangGraph guardrail -> plan -> retrieve -> verify -> response topology.
- Copy the repository layout convention above verbatim: `backend/{app,pipeline,evals,tests}` and `frontend/{src,tests}`. Do not re-derive it per project.
- Reuse the `offset`/`total`/`page_size`/`has_more` contract, deterministic ranking, and corpus-fingerprint LRU refresh behavior as one unit.
- Keep the project-independent cache implementation and pagination UI styles identical across sibling projects; substitute each project's domain fields and labels.
- Replace the fixture loader, chunker and authority/domain verifier per project.
- Keep the same degraded fallback, trace and human-review patterns for high-risk projects.
- Use project-specific queue decisions: RabbitMQ for document/task jobs, Kafka for continuous event streams.
