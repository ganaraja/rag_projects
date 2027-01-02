# The Field Medic's Library — Reusable Prompts and Implementation Learnings

Consolidated from `01-open-casebook` and extended with the pagination, result-filtering
and caching prompts. The prompt log is the durable artifact: keep appending rather than
re-deriving decisions per project.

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

Is there pagination when the number of search results exceed a limit?

Add offset paging to the search API and a pager to the UI.

- Keep `max_results` as the page size; add a separate `offset` (`ge=0`, `le=10_000`). Do not overload `max_results` to mean an end index.
- Return `total`, `offset`, `page_size` and `has_more` per mode.
- Fetch one row past the page (`offset + limit + 1`) so `has_more` is exact on the final page; otherwise a full last page renders a dead "next" button.
- Page by slicing a stable full ranking, not by re-querying with a different limit.
- Compose the answer from the top of the ranking regardless of offset, so paging cannot change the answer or its citations.
- Paging one column must not disturb the others: request a single mode with `generate_answer: false` and merge into that column.
- Show the pager only when a column actually overflows.

## Prompt 19 — Search within results (and the anti-pattern to avoid)

You need to balance readability and pagination and also a search bar to search within the results if there are many search results.

- Add a single toolbar filter that drives every column. Match case-insensitively across citation, authority, text, section type, scope and date.
- Report how many rows the filter hid, show an explicit empty state, and reset the page cursor when the filter changes.
- **Do not add a search box per column.** A per-column filter duplicates the toolbar control, adds four inputs to the view, and reads as clutter. If one is added, remove it when asked — the toolbar control is sufficient.

## Prompt 20 — Caching with freshness

Have you thought of caching for all the repeated queries but should be updated every time the database is updated. Stale old cache should not screen the new ones when they get added in the database. Maybe NRU or LRU algorithms can be implemented on the cache to maximise the speed of retrieval.

- Cache retrieval results in `backend/app/cache.py` using **LRU** (`OrderedDict`), with a TTL as a backstop. LRU over NRU: interactive traffic is clustered, so recency predicts reuse and a reference bit carries no extra information.
- Key entries on a **corpus fingerprint** so a result computed before a corpus change is unreachable afterwards rather than merely stale.
- Fingerprint from the corpus file's `size` + `mtime_ns`.
- **Invalidating is not enough — reload the corpus in place.** The process holds a snapshot and a BM25 index from import time; without a rebuild, stale entries are replaced by equally stale ones and the new data is never visible. Mutate the corpus object so the references the API captured at import keep pointing at current data.
- Refresh before consulting the cache, never after.
- If the fingerprint cannot be read, disable the cache entirely rather than serving possibly-stale entries.
- Store copies, not shared references: the API layer filters and re-pages the returned structures.
- Expose cache stats on `/health/ready` and a `cache: hit|miss` marker in the trace.
- **Fix determinism first.** Caching is only safe because ranking is deterministic; with a sampled query rewrite or unstable tie-breaking a cache freezes an arbitrary result.

## Prompt 21 — Propagate to all projects

Transfer the pagination and caching work into LEARNINGS.md and prompts.md, and extend it to all the other projects where this was not implemented.

- Write `LEARNINGS.md` and `prompts.md` for every project, not just the reference one.
- Propagate the code, not just the notes: the projects differ only by project-specific substitutions, so apply the same edit to each and keep authority labels, class names, ports and env prefixes local.
- Keep `backend/app/cache.py` and `frontend/src/styles.css` byte-identical across projects.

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
23. The citation gate is load-bearing: a hosted model frequently cites a source it recalls rather than one that was retrieved, so an answer must name a retrieved citation or be replaced by the deterministic template answer.
24. Surface `trace.model_mode` in the UI so a demo can show which provider served the answer; keep the label mapping in one helper and test both branches.
25. Test the agent with a stub LLM that records calls: plan rewrite is used for retrieval, a citation-bearing answer is accepted, an unretrieved citation is rejected, and a refused question never calls the model.
26. Normalise markdown and whitespace before the citation gate; models italicise titles and exact matching rejects grounded answers.
27. Pick the local model empirically: a 27B model routed and synthesised correctly where a 4B model returned `refuse` and mangled citations. Make Ollama timeouts configurable (~20 s per call for 27B).
28. Force the deterministic provider in `backend/tests/conftest.py` so a local `.env` with Ollama enabled does not slow the test suite to ~40 s per API test.
29. Provide `start.sh`/`stop.sh` that manage the whole stack (Docker, Ollama, index, backend, frontend). Make start idempotent, record PIDs in `.run/`, and have stop kill both the recorded PID and anything still listening on the port.
30. Only stop Ollama if the script started it (sentinel file); leave a pre-existing daemon alone. Verify ports are free at the end of stop and exit non-zero if not.
31. Segregate by role: `backend/{app,pipeline,evals,tests}` and `frontend/{src,tests}`. Tests never sit beside application code; pipeline/eval scripts never sit inside the importable `app` package. Apply this to every project without being asked again.
32. A moved script is no longer a sibling of `app`, so it must insert `backend/` into `sys.path` before importing. Do not add `# noqa: E402` — it is not enabled and trips `RUF100`.
33. Resolve generated output paths from `__file__` (`PROJECT_ROOT / "results"`), not from the current working directory.
34. Break score ties on a stable field (`key=lambda item: (-score, item["chunk_id"])`) in every ranking path, including the vector-store adapter. Hash embeddings and BM25 both produce exact ties, and an unstable order makes offset paging return the same chunk on two pages.
35. Pin the LLM planning call to `temperature: 0` and cache the rewrite per question. A sampled rewrite makes the same question search a different query on each request, which breaks both paging and caching.
36. Pagination belongs in the backend: the UI cannot know whether more results exist. Add `offset` alongside `max_results` (page size), return `total`/`page_size`/`has_more`, and fetch one row past the page so `has_more` is exact.
37. `total` from a windowed fetch is an upper bound, not a corpus count. Label it accordingly in the UI or issue a real count query.
38. Compose the answer from the top of the ranking, never from the requested page, or paging changes the synthesized answer.
39. Page by slicing a stable full ranking rather than re-querying with a different limit, so page boundaries do not move.
40. A single toolbar filter beats a per-column search box: one control, less clutter, and no duplicated state. Report hidden counts and show an empty state.
41. Cache only when retrieval is deterministic; otherwise the cache freezes an arbitrary result. Fix determinism before adding a cache.
42. Use LRU for interactive retrieval traffic; recency predicts reuse better than an NRU reference bit when the same questions recur.
43. Key cache entries on a corpus fingerprint so stale entries are unreachable after a corpus change rather than merely stale.
44. Invalidating the cache is not enough: the corpus and its BM25 index must be rebuilt in place, or stale entries are replaced by equally stale ones and new records stay invisible.
45. Refresh the corpus before consulting the cache, and disable caching entirely when the fingerprint is unreadable.
46. Store copies in the cache, not shared references, because the API layer filters and re-pages what it returns.
47. Expose cache statistics on the health endpoint and a hit/miss marker in the trace so caching is demonstrable rather than invisible.
48. When a test replaces `global.fetch`, re-read `global.fetch` afterwards. A reference captured before the replacement points at the previous, already-settled call and the test times out.
49. Playwright's `page.waitForFunction` signature is `(fn, arg, options)`; passing options second silently uses the 10 s default and times out against a 27B model.
50. Propagate fixes by codemod when sibling projects differ only by substitutions, and keep project-independent files byte-identical rather than editing each by hand.

## Prompt 2 — Project-specific eyebrow copy

- Eyebrow copy: "Grounded answer" (used in the answer panel)
- Header eyebrow: "Signal Retrieval" (used in the toolbar)

## Prompt 3 — 12 Pharmacovigilance Monitor-type project implementation

Implement the 12 Pharmacovigilance Monitor MVP with:

- Use "Grounded answer" for the answer panel eyebrow (vs "Grounded guidance" for medical projects).
- Keep `max_results` as the page size; add a separate `offset` (`ge=0`, `le=10_000`).
- Return `total`, `offset`, `page_size` and `has_more` per mode.
- Fetch one row past the page (`offset + limit + 1`) so `has_more` is exact on the final page.
- Page by slicing a stable full ranking, not by re-querying with a different limit.
- Compose the answer from the top of the ranking regardless of offset.
- Paging one column must not disturb the others: request a single mode with `generate_answer: false` and merge into that column.
- Show the pager only when a column actually overflows.

## Prompt 4 — Search within results

- Add a single toolbar filter that drives every column. Match case-insensitively across citation, authority, text, section type, scope and date.
- Report how many rows the filter hid, show an explicit empty state, and reset the page cursor when the filter changes.
- **Do not add a search box per column.** A per-column filter duplicates the toolbar control, adds four inputs to the view, and reads as clutter.

## Prompt 5 — Caching with freshness

- Cache retrieval results in `backend/app/cache.py` using **LRU** (`OrderedDict`), with a TTL as a backstop.
- Key entries on a **corpus fingerprint** so a result computed before a corpus change is _unreachable_ afterwards rather than merely stale.
- Fingerprint from the corpus file's `size` + `mtime_ns`.
- **Invalidating is not enough — reload the corpus in place.** Rebuild the corpus in place on fingerprint change so references the API captured at import keep pointing at current data.
- Refresh before consulting the cache, never after.
- Expose cache stats (`hits`, `misses`, `evictions`, `invalidations`, `hit_rate`) on `/health/ready` and a `cache: hit|miss` marker in the response trace.

## Prompt 6 — Model choice

- Use OpenRouter as the default optional LLM provider alongside Ollama and template fallback.
- Configure via `OPEN_12 PHARMACOVIGILANCE MONITOR_API_KEY`, `_MODEL` and `_BASE_URL`; send `Authorization`, `HTTP-Referer` and `X-Title`; request `response_format: json_object` for planning.
- Pin the plan call to `temperature: 0` and cache the rewrite per question.
