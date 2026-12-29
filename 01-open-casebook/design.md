# Open Casebook — MVP Architecture and Production Design

Status: Proposed for review  
Implementation: Not started  
Scope: Address the MVP in `requirements.md` while defining an evolution path to production

## 1. Design Goals

1. Run the complete MVP on a Mac M5 laptop with 128 GB RAM, preferably offline after ingestion and model setup.
2. Return binding, cited Illinois precedent quickly and honestly.
3. Separate sparse retrieval, dense retrieval, hybrid fusion, reranking and authority ranking so every stage is measurable.
4. Continuously ingest source updates without manual rebuilding or downtime.
5. Preserve enough metadata to support the full 220,000-case corpus and jurisdiction expansion.
6. Use React for the frontend, FastAPI for the backend, Jest for frontend tests and pytest for backend tests.
7. Keep infrastructure-local for the MVP and provider-independent for production.

## 2. MVP Success Criteria

- 5,000–10,000 Illinois cases in the demo index, plus approximately 500 Seventh Circuit/N.D. Illinois cases.
- BM25, dense, hybrid and reranked modes visible in the UI.
- Hybrid + reranking should outperform BM25 on the 20-query set, or the evaluation report must explain why it does not.
- p95 end-to-end retrieval latency below 2 seconds for the demo corpus.
- Every displayed citation is verified against a retrieved document or chunk.
- Request guardrails reject off-topic and adversarial questions.
- The demo works after models and indexes are downloaded and cached.
- One setup command prepares dependencies, one index command creates indexes, and one demo command starts the application.

## 3. System Context

```mermaid
flowchart LR
    User[Legal researcher] --> UI[React web application]
    Admin[Data operator] --> Pipeline[Data pipeline operator]

    UI --> API[FastAPI backend]
    API --> Retrieval[Retrieval orchestrator]
    API --> Eval[Evaluation service]

    Pipeline --> Scheduler[Scheduled ingestion]
    Scheduler --> Sources[CAP / CourtListener sources]
    Sources --> Ingest[Ingestion workers]

    Ingest --> Meta[(PostgreSQL MVP metadata)]
    Ingest --> BM25[(BM25 index)]
    Ingest --> Vector[(Qdrant vector index)]
    Ingest --> Objects[(Versioned artifacts)]

    Retrieval --> Meta
    Retrieval --> BM25
    Retrieval --> Vector
    Retrieval --> Reranker[Cross-encoder]
    Retrieval --> Guardrails[Guardrails]

    Eval --> Dataset[(Test queries and labels)]
    Eval --> Reports[(HTML / JSON / PNG reports)]
```

## 4. Logical Architecture

```mermaid
flowchart TB
    subgraph Web[React frontend]
        Search[Search and results]
        Compare[Mode comparison]
        Lab[Retrieval laboratory]
        Explain[Source evidence]
    end

    subgraph API[FastAPI application]
        Router[API routers]
        QuerySvc[Query service]
        RetrievalSvc[Retrieval service]
        AnswerSvc[Answer service]
        EvalSvc[Evaluation service]
        UpdateSvc[Update and status service]
    end

    subgraph Domain[Domain services]
        Guard[Request / response guardrails]
        Transform[Query transformation]
        RRF[Reciprocal rank fusion]
        Authority[Authority and recency ranking]
        Citation[Citation verifier]
        Chunker[Opinion chunker]
    end

    subgraph Adapters[Infrastructure adapters]
        DocStore[Case and chunk repository]
        Sparse[BM25 adapter]
        Dense[Vector adapter]
        Rerank[Cross-encoder adapter]
        Embed[Embedding adapter]
        ObjectStore[Artifact store]
    end

    Web --> Router
    Router --> QuerySvc
    QuerySvc --> Guard
    QuerySvc --> Transform
    QuerySvc --> RetrievalSvc
    RetrievalSvc --> Sparse
    RetrievalSvc --> Dense
    RetrievalSvc --> RRF
    RetrievalSvc --> Rerank
    RetrievalSvc --> Authority
    RetrievalSvc --> AnswerSvc
    AnswerSvc --> Citation
    RetrievalSvc --> DocStore

    EvalSvc --> Sparse
    EvalSvc --> Dense
    EvalSvc --> Rerank
```

The architecture uses interfaces and dependency injection. The MVP supplies PostgreSQL, Qdrant and local model implementations. Production supplies a managed PostgreSQL service, object storage, a distributed vector store and queued workers without changing the API or React contract.

## 5. Frontend Design

### 5.1 Technology

- React 18 or newer with TypeScript.
- Vite.
- React Router.
- Zustand or an equivalent small state store.
- TanStack Query for API state and cache invalidation.
- Vitest or Jest and React Testing Library.
- Recharts or a local SVG chart component for evaluation charts.

### 5.2 Product Views

| View                 | Purpose                                                                  |
| -------------------- | ------------------------------------------------------------------------ |
| Search               | User question, request guardrail status, grounded answer and case cards  |
| Compare              | Same question through BM25, dense, RRF and reranked retrieval            |
| Case Detail          | Citation, court, date, section type, source text and evidence highlights |
| Retrieval Laboratory | Chunking, embedding dimension and reranker comparisons                   |
| Evaluation           | MAP@10, NDCG@10, MRR, Recall and latency reports                         |
| Data Status          | Last source snapshot, ingestion job, index version and errors            |

### 5.3 React Component Breakdown

```text
src/
├── api/
│   └── openCasebookApi.ts
├── components/
│   ├── SearchBox/
│   ├── AnswerPanel/
│   ├── CaseCard/
│   ├── RetrievalModeTabs/
│   ├── AuthorityBadge/
│   ├── EvidenceCitation/
│   ├── GuardrailNotice/
│   ├── MetricChart/
│   └── IngestionStatus/
├── pages/
│   ├── SearchPage.tsx
│   ├── ComparisonPage.tsx
│   ├── LabPage.tsx
│   ├── EvaluationPage.tsx
│   └── DataStatusPage.tsx
├── hooks/
├── stores/
└── test-utils/
```

### 5.4 Frontend API Contracts

#### Search

`POST /api/v1/search`

```json
{
  "question": "What Illinois cases apply when a tenant withholds rent for broken heat?",
  "modes": ["bm25", "dense", "hybrid", "reranked"],
  "jurisdiction": "IL",
  "court_filter": null,
  "max_results": 10,
  "generate_answer": true
}
```

The UI should render partial results, loading per stage and explicit abstentions instead of blank screens.

#### Jobs

`GET /api/v1/ingestion/jobs/{job_id}`

#### Evaluation

`GET /api/v1/evaluation/latest`

### 5.5 Frontend Testing Contract

Jest with React Testing Library must cover each development step:

| Step         | Jest coverage                                                     |
| ------------ | ----------------------------------------------------------------- |
| Search box   | empty input, valid input, submission, keyboard submission         |
| Guardrails   | off-topic result, adversarial result, normal query                |
| Answer panel | citation rendering, insufficient evidence, generated claim blocks |
| Case card    | binding/persuasive badge, missing date, source link               |
| Mode tabs    | loading, four modes, no result and API error states               |
| Comparison   | result rank changes, reranker evidence, authority ordering        |
| Charts       | zero results, complete metrics and chart labels                   |
| Data status  | healthy, ingesting, failed and stale index states                 |

Jest coverage should target at least 85% lines for MVP UI code and 100% for guardrail and citation presentation behavior.

## 6. Backend Design

### 6.1 Technology

- Python 3.13 recommended for local development.
- FastAPI.
- Pydantic v2 settings and schemas.
- Uvicorn.
- SQLAlchemy and Alembic for PostgreSQL metadata and schema migrations.
- `asyncpg` or psycopg for PostgreSQL connectivity.
- Pydantic-Settings for environment configuration.
- `httpx` for source and optional model providers.
- `sentence-transformers` or ONNX Runtime for local embeddings.
- Qdrant CPU for MVP dense retrieval.
- BM25 implementation or Tantivy bindings for sparse retrieval.
- Cross-encoder through `sentence-transformers` or ONNX Runtime.
- Celery, RQ or `faststream`-compatible jobs in production; the MVP can use an in-process worker behind the same interface.

### 6.2 Backend Package Layout

```text
backend/
├── app/
│   ├── api/
│   │   ├── dependencies.py
│   │   ├── search.py
│   │   ├── cases.py
│   │   ├── evaluation.py
│   │   └── ingestion.py
│   ├── core/
│   │   ├── config.py
│   │   ├── logging.py
│   │   └── errors.py
│   ├── domain/
│   │   ├── models.py
│   │   ├── chunking.py
│   │   ├── fusion.py
│   │   ├── authority.py
│   │   ├── guardrails.py
│   │   └── citations.py
│   ├── services/
│   │   ├── ingestion_service.py
│   │   ├── query_service.py
│   │   ├── retrieval_service.py
│   │   ├── answer_service.py
│   │   └── evaluation_service.py
│   ├── repositories/
│   │   ├── case_repository.py
│   │   ├── chunk_repository.py
│   │   └── job_repository.py
│   ├── adapters/
│   │   ├── bm25_adapter.py
│   │   ├── Qdrant_adapter.py
│   │   ├── reranker_adapter.py
│   │   ├── embedding_adapter.py
│   │   └── source_adapters/
│   │       ├── harvard_cap.py
│   │       └── courtlistener.py
│   └── main.py
├── pipeline/
│   ├── cli.py
│   ├── extract.py
│   ├── normalize.py
│   ├── chunk.py
│   ├── embed.py
│   ├── validate.py
│   └── publish.py
└── tests/
```

### 6.3 API Modules

| Module                    | Responsibility                                             |
| ------------------------- | ---------------------------------------------------------- |
| `/api/v1/search`          | query validation, guardrails, retrieval, answer, citations |
| `/api/v1/cases/{case_id}` | case metadata and source document                          |
| `/api/v1/evaluation`      | runs, metrics and report artifacts                         |
| `/api/v1/ingestion/jobs`  | queue, inspect and retry ingestion                         |
| `/api/v1/indexes`         | active index versions and promotion status                 |
| `/health/live`            | process liveness                                           |
| `/health/ready`           | indexes, metadata store and reranker availability          |

## 7. Data Model

```mermaid
erDiagram
    CASE ||--o{ OPINION_CHUNK : contains
    CASE ||--o{ CITATION_EDGE : cites
    CASE ||--o{ INGESTION_CASE_STATE : has
    OPINION_CHUNK ||--o{ EMBEDDING_ARTIFACT : represented_by
    OPINION_CHUNK ||--o{ SEARCH_TERM : indexed_by
    INDEX_VERSION ||--o{ EMBEDDING_ARTIFACT : includes
    INGESTION_JOB ||--o{ INGESTION_CASE_STATE : processes

    CASE {
        string case_id PK
        string citation
        string court
        date decision_date
        string jurisdiction
        json subject_areas
        string source_id
        string source_url
        string source_hash
        datetime ingested_at
    }

    OPINION_CHUNK {
        string chunk_id PK
        string case_id FK
        string section_type
        text content
        int start_offset
        int end_offset
        json metadata
        string source_hash
    }

    INGESTION_JOB {
        uuid job_id PK
        string source
        string status
        datetime started_at
        datetime finished_at
        string cursor
        json counters
        text error
    }

    INDEX_VERSION {
        string index_version PK
        string base_snapshot
        string embedding_model
        int dimensions
        string status
        datetime published_at
    }
```

Content is immutable once chunked. An update creates a new source snapshot and a new index version. The active application only switches to a fully validated index.

## 8. Continuous Data Pipeline

### 8.1 Pipeline Goals

- Continuously detect new Illinois and Seventh Circuit opinions.
- Re-ingest changed or superseded opinions when the source hash changes.
- Separate de-duplication, parsing, chunking and index publication.
- Support reprocessing without changing the currently served index.
- Preserve source provenance for every retrieved chunk.

### 8.2 Pipeline Stages

```mermaid
flowchart LR
    Schedule[Scheduled / on-demand trigger] --> Discover[Discover source IDs]
    Discover --> Delta[Change detection]
    Delta --> Download[Download and checksum]
    Download --> Parse[Normalize JSON / text]
    Parse --> Validate[Schema and citation validation]
    Validate --> Chunk[Structure-aware chunking]
    Chunk --> Dedupe[Case / chunk de-duplication]
    Dedupe --> Embed[Embedding generation]
    Embed --> Build[Build candidate sparse and dense indexes]
    Build --> Eval[Smoke retrieval and regression evaluation]
    Eval --> Promote[Atomically promote index version]
    Promote --> Report[Status and change report]

    Download -. retry .-> Queue[Retry queue]
    Parse -. quarantine .-> DLQ[Quarantine bucket]
```

### 8.3 Incremental Update Sequence

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant D as Source Adapter
    participant W as Pipeline Worker
    participant DB as Metadata Store
    participant I as Index Builder
    participant R as Registry
    participant API as FastAPI

    S->>D: discover changed records since cursor
    D-->>W: source IDs and source hashes
    W->>D: download only changed records
    D-->>W: opinion JSON / text
    W->>W: parse, validate and chunk
    W->>DB: upsert case and chunks
    W->>I: build candidate index
    I-->>I: BM25, Qdrant and embedding artifacts
    W->>I: run smoke checks and 20-query evaluation
    I-->>R: validated candidate index
    R->>R: atomically activate candidate
    R-->>API: publish active index version
    API-->>S: job complete with counters
```

### 8.4 Scheduling and Reliability

MVP scheduling:

- Run a daily discovery job.
- Re-run failed records with exponential retry.
- Maintain a cursor and source snapshot timestamp.
- Store source hash and normalized hash per case.
- Skip unchanged records.
- Rechunk only on parser or chunking-version changes.
- Reembed only on embedding-model or dimensions changes.

Production scheduling:

- Move the scheduler to Kubernetes CronJob or a managed scheduler.
- Move worker execution to a durable queue.
- Use object storage for source snapshots and index artifacts.
- Keep PostgreSQL for metadata and increase managed service capacity.
- Move dense retrieval to Qdrant, Milvus or managed PostgreSQL/vector infrastructure.
- Enable table partitioning and incremental vector upserts.

### 8.5 Continuous Update Service Interface

```python
class SourceAdapter(Protocol):
    async def discover(self, cursor: str | None) -> DiscoveryPage: ...
    async def download(self, source_id: str) -> SourceDocument: ...


class ChunkingPort(Protocol):
    def chunk(self, opinion: ParsedOpinion) -> list[Chunk]: ...


class IndexPublisher(Protocol):
    async def publish(self, candidate: CandidateIndex) -> IndexVersion: ...
```

Every source adapter, chunker, embedding model and vector store implements a replaceable interface.

## 9. Retrieval Design

### 9.1 Retrieval Sequence

```mermaid
sequenceDiagram
    participant U as React UI
    participant API as FastAPI
    participant G as Guardrail
    participant Q as Query transformer
    participant B as BM25
    participant D as Dense Qdrant
    participant F as RRF fusion
    participant R as Cross-encoder
    participant A as Authority ranker
    participant C as Citation verifier

    U->>API: question and filters
    API->>G: validate request
    G-->>API: allowed or rejected
    API->>Q: raw question
    Q-->>API: rewritten query and optional HyDE
    API->>B: retrieve top-20
    API->>D: retrieve top-20
    API->>F: merge rankings
    F-->>R: top-20 candidates
    R-->>A: reranked candidates
    A-->>C: authority-weighted candidates
    C-->>API: verified chunks and evidence
    API-->>U: answer, case cards and metrics
```

### 9.2 Stage Responsibilities

| Stage              | MVP implementation                                  | Production evolution                    |
| ------------------ | --------------------------------------------------- | --------------------------------------- |
| Request guardrail  | rule-based classifier + optional local classifier   | policy service and monitored model      |
| Query transform    | optional rewrite or HyDE                            | cache and model routing                 |
| Sparse retrieval   | BM25-backed on-disk index, with PostgreSQL metadata | OpenSearch or Elasticsearch             |
| Dense retrieval    | Qdrant CPU                                          | distributed vector database             |
| Fusion             | RRF, k=60                                           | configurable fusion and learned weights |
| Rerank             | CPU cross-encoder                                   | GPU, ONNX or hosted reranker            |
| Authority          | court/jurisdiction/date rules                       | jurisdiction-aware rule engine          |
| Answer grounding   | retrieved chunk templates plus optional LLM         | grounded generation with citations      |
| Response guardrail | citation existence check                            | PII, hallucination and policy checks    |

### 9.3 Authority Ranking

Authority ranking must remain a separately visible stage:

- Illinois Supreme Court: binding in Illinois.
- Illinois Appellate Court: binding in its district.
- Illinois Circuit Court: local persuasive/binding role documented by jurisdiction.
- Seventh Circuit/N.D. Illinois: federal binding/persuasive status shown accurately.
- Out-of-state: persuasive only.
- Recency: mild boost, never a substitute for controlling authority.
- Superseded status: visible and excluded from automatic conclusions where detectable.

The authority rule engine must use court hierarchy data rather than infer a binding category from the result text.

## 10. Enrichment and Structured Bridge

The original brief does not require GraphRAG or Text-to-SQL. The MVP may therefore avoid them, but all interfaces remain extensible:

- Lightweight RAPTOR-style case summaries can be added as derivative chunk types.
- A structured metadata query layer can handle court, date, jurisdiction and citation filters.
- A future Text-to-SQL adapter can translate natural-language metadata questions against the catalog database.
- Document and structured retrieval are routed independently and can be combined for an answer.

No enrichment or structured bridge is allowed to invent a citation or alter an opinion's text.

## 11. Deployment Topology

### 11.1 Laptop MVP

```mermaid
flowchart LR
    Browser[Browser] --> Frontend[React dev server / build]
    Frontend --> API[FastAPI 127.0.0.1]
    API --> PG[(PostgreSQL)]
    API --> Qdrant[(Qdrant)]
    API --> BM25[(BM25)]
    API --> Models[(Local Hugging Face / ONNX models)]

    Scheduler[Local APScheduler] --> Pipeline[Pipeline worker]
    Pipeline --> PG
    Pipeline --> Qdrant
```

Expected local process model:

- React on port 5173 or a static build.
- FastAPI on port 8000.
- PostgreSQL in Docker on port 5432, with a named volume for local persistence.
- Alembic migrations run before API startup.
- Qdrant and BM25 artifacts under versioned `indexes/{version}/` directories.
- Ingestion and model cache outside source control.
- Start infrastructure with `docker compose up -d postgres`; application processes run natively on macOS.

### 11.2 Production Target

```mermaid
flowchart TB
    CDN[CDN] --> Web[React static application]
    Web --> Gateway[API gateway]
    Gateway --> API[FastAPI replicas]

    API --> PG[(PostgreSQL + metadata)]
    API --> BM25S[(OpenSearch)]
    API --> Vector[(Managed vector store)]
    API --> Cache[(Redis cache)]

    Source[Scheduled source discovery] --> Queue[Durable job queue]
    Queue --> Workers[Ingestion workers]
    Workers --> Lake[(Object storage / raw snapshots)]
    Workers --> PG
    Workers --> BM25S
    Workers --> Vector
    Workers --> Registry[Index registry]

    Registry --> API
    API --> Observability[Logs / metrics / traces]
```

## 12. Security and Legal Controls

- No authentication on the local MVP; production requires SSO/OIDC and role-based access.
- Read-only local source data.
- Audit log for ingestion, index promotion and answers.
- Source links and original opinion text retained.
- Visible disclaimer that the product is research aid, not legal advice.
- Citation verification enforced by backend, not only UI presentation.
- Rate limits and request limits in production.
- PII handling rules for future stored sessions.
- Signed or hashed index artifacts and immutable source snapshots.

## 13. Observability

Track:

- Search latency per stage.
- BM25, dense and reranked result counts.
- Cache hit and miss rate.
- LLM rewrite and answer fallback usage.
- Guardrail rejection count and false-positive review samples.
- Citation verification success and failure.
- Index age and source cursor age.
- Ingestion success, skip, retry and quarantine counts.
- MAP@10, NDCG@10, MRR and Recall@20 regressions.

The MVP should expose a `/metrics` Prometheus endpoint and structured JSON logs.

## 14. Backend Testing Plan

Pytest tests for every development increment:

| Increment                 | pytest coverage                                                 |
| ------------------------- | --------------------------------------------------------------- |
| Models                    | valid cases, invalid dates, court normalization                 |
| CAP/CourtListener adapter | JSON fixtures, pagination, source hash, missing fields          |
| Chunker                   | each opinion section, overlap, oversize text, metadata          |
| Repository                | insert, update, dedupe, query filters                           |
| BM25                      | exact citations, keyword wins, empty corpus                     |
| Embeddings                | fixed seed, dimensions, model cache                             |
| Qdrant                    | index build, update, reload and invalid IDs                     |
| RRF                       | rank-only, tie, top-k and duplicate candidates                  |
| Reranker                  | candidate ordering and latency budget                           |
| Authority                 | binding/persuasive court hierarchy and date rules               |
| Guardrails                | prompt injection, off-topic and ambiguous questions             |
| Citation verifier         | valid citation, hallucinated citation, missing source           |
| Query service             | stage fallback and timeout behavior                             |
| Answer service            | grounded claim and insufficient-evidence abstention             |
| Pipeline                  | retry, skip unchanged, quarantine and atomic promotion          |
| API                       | status codes, schema validation and end-to-end mocked retrieval |

### Suggested Backend Commands

```bash
pytest tests/unit
pytest tests/integration
pytest tests/evaluation
ruff check backend pipeline
ruff format --check backend pipeline
```

## 15. Frontend Testing Plan

Jest test suites should sit beside or below components:

```text
src/components/SearchBox/SearchBox.test.tsx
src/components/AnswerPanel/AnswerPanel.test.tsx
src/components/CaseCard/CaseCard.test.tsx
src/pages/ComparisonPage.test.tsx
src/pages/LabPage.test.tsx
src/pages/DataStatusPage.test.tsx
```

Tests should verify loading, success, empty and error states and should mock API contracts rather than the full backend. Playwright is a later end-to-end addition, outside Jest's unit/component responsibility.

## 16. End-to-End Acceptance Tests

Automated acceptance tests should verify:

1. A clean environment can ingest a pinned fixture corpus.
2. `make index` creates BM25 and Qdrant artifacts.
3. `/api/v1/search` returns the case for a known habitability fixture.
4. BM25-only, dense, RRF and reranked modes return separate evidence sets.
5. Illinois authority outranks a persuasive out-of-state case.
6. Hallucinated case names cannot pass the response guardrail.
7. A representative query completes under the MVP latency target.
8. `make eval` produces metrics and failure analysis.
9. React renders the answer, case card and source links from the API schema.
10. A new source snapshot can be ingested without replacing the active index until validation passes.

## 17. MVP Delivery Phases

### Phase A: Repository and Contracts

- Add monorepo structure or project workspaces.
- Add FastAPI schemas and React TypeScript API types.
- Configure pytest and Jest.
- Write fixture data and contract tests.

Exit: backend health endpoint and React shell pass tests.

### Phase B: Fixture Ingestion and Chunking

- Implement Harvard/CourtListener adapters.
- Create normalized case and chunk records.
- Implement structure-aware chunking.
- Store source hash and provenance.

Exit: fixtures produce the documented chunk schema and unit tests pass.

### Phase C: BM25 and Dense Retrieval

- Implement BM25 and Qdrant adapters.
- Add embedding cache and model configuration.
- Implement retrieval result and stage trace schemas.

Exit: both indexes build and can be queried through FastAPI tests.

### Phase D: Fusion and Reranking

- Implement RRF, cross-encoder reranking and authority ranking.
- Compare all four UI modes.

Exit: acceptance query and rank behavior pass and the reranker latency is measured.

### Phase E: Grounding and Guardrails

- Implement request guardrail, citation verifier and answer fallback.
- Add React result and warning states.

Exit: hallucinated citations are blocked in backend and frontend tests.

### Phase F: Evaluation and Incremental Updates

- Implement evaluation runner and HTML/JSON/PNG reports.
- Implement incremental discovery, candidate build and atomic publication.
- Add scheduled local job runner.

Exit: one `make update` cycle ingests a fixture update, evaluates it and promotes or rejects it.

### Phase G: Demo Readiness

- Add side-by-side comparison and prebuilt charts.
- Record a two-minute fallback demo.
- Add a visible legal-advice disclaimer.

Exit: full definition of done in `requirements.md` is demonstrated.

## 18. Key Design Decisions Requiring Confirmation

1. Keep local Docker PostgreSQL for the MVP and use a managed PostgreSQL service for production.
2. Use Qdrant for all MVP indexes or use an HNSW library in the MVP.
3. Use an optional LLM for rewrite and summary or keep all MVP answers template-based.
4. Use Harvard CAP as primary source despite API availability and bulk-download verification needs.
5. Use one all-purpose embedding model or compare a small general model and LegalBERT.
6. Use BM25 field boosts for citation and holding text.
7. Decide whether RAPTOR-style summaries are required for the MVP five-pillar demonstration.
8. Decide whether 20 expert-style labels are sufficient or 50+ held-out queries are required before implementation.

## 19. Open Risks

| Risk                              | Design response                                                |
| --------------------------------- | -------------------------------------------------------------- |
| Source API or bulk format changes | source adapter, fixture snapshots and retry/quarantine         |
| Opinion parsing misses holdings   | parser versions, confidence metadata and manual sampled report |
| Citation hallucination            | backend citation verifier and no-response fallback             |
| Authority hierarchy wrong         | separate court metadata and documented jurisdiction rules      |
| Poor reranker latency             | rerank top-20 only, cache and optional ONNX export             |
| Stale source data                 | visible source and index age; scheduled incremental pipeline   |
| Partial deployment                | atomic index promotion and rollback-ready artifacts            |
| Laptop resource differences       | benchmark on 128 GB M5 plus configurable limits                |

## 20. Implementation Readiness

This design is ready for review, with implementation intentionally deferred. When confirmed, implementation should begin with repository contracts and fixture tests, then build the pipeline and retrieval stages incrementally under pytest and Jest gates.

## Agentic Orchestration and MCP Extension

### 1. Framework choice

Use **LangGraph** as the primary orchestration state machine. LangGraph is the best fit for these RAG products because it supports explicit state, typed branches, cycles, checkpointing, retries and human approval while keeping retrieval and SQL behavior auditable.

Use **Google ADK** only when a Google-model or Gemini/Vision subagent provides a specific advantage, such as multimodal page analysis or a specialist reviewer. Use **AWS Strands Agents** only for AWS-hosted deployments that benefit from Bedrock, Lambda and IAM-native tool loops. Both remain behind framework-adapter interfaces so the MVP can run LangGraph alone.

### 2. Agent graph

```mermaid
flowchart LR
    Request[User or operator request] --> Guard[Guardrail node]
    Guard --> Planner[LangGraph query planner]
    Planner --> Route{Typed route}
    Route --> BM25[BM25 MCP tool]
    Route --> Dense[Qdrant MCP tool]
    Route --> SQL[PostgreSQL MCP tool]
    Route --> Graph[Graph MCP tool]
    Route --> Source[Source/update MCP tool]
    BM25 --> Fuse[Fusion and reranking node]
    Dense --> Fuse
    SQL --> Fuse
    Graph --> Fuse
    Source --> Fuse
    Fuse --> Evidence[Evidence and citation verifier]
    Evidence --> Risk{High risk or low confidence?}
    Risk -->|Yes| Human[Human review checkpoint]
    Risk -->|No| Compose[Grounded response node]
    Human --> Compose
    Compose --> Trace[PostgreSQL trace and checkpoint]
```

### 3. MCP architecture

```mermaid
flowchart TB
    subgraph Orchestrator[Agent orchestrator]
        Lang[LangGraph primary state machine]
        OptionalADK[Google ADK specialist adapter]
        OptionalStrands[Strands AWS specialist adapter]
    end

    subgraph MCP[MCP tool plane]
        PGTool[PostgreSQL MCP server]
        QTool[Qdrant MCP server]
        BMTool[BM25 MCP server]
        SourceTool[Source ingestion MCP server]
        EvalTool[Evaluation MCP server]
        CiteTool[Citation verifier MCP server]
    end

    Lang --> PGTool
    Lang --> QTool
    Lang --> BMTool
    Lang --> SourceTool
    Lang --> EvalTool
    Lang --> CiteTool
    OptionalADK -.optional tool calls.-> MCP
    OptionalStrands -.optional tool calls.-> MCP
```

### 4. Tool contracts

MCP tools expose JSON-schema inputs and typed outputs. At minimum:

- `postgres.query`: SELECT-only templates, with allow-listed tables and row limits.
- `qdrant.search`: collection, filters, top-k and trace ID.
- `bm25.search`: corpus, query, filters and result explanations.
- `graph.traverse`: seed node, relation allow-list, hop limit and provenance.
- `source.discover` and `source.ingest`: source ID, snapshot ID and immutable cursor.
- `citation.verify`: answer claims, evidence chunk IDs and source version.
- `evaluation.run`: test set, pipeline mode, metrics and report path.

All tools require authentication in production, least-privilege identities and mutation approval.

### 5. State and human control

- Pydantic models define agent state and tool arguments.
- PostgreSQL stores checkpoints, execution traces and idempotency keys.
- LangGraph nodes are retryable and resumable.
- Tool-call count, wall-clock time and retry count are bounded.
- High-risk, low-confidence or unverified outputs pause at a human-review node.
- React receives a redacted execution trace and operator-approved resume actions.

### 6. MCP and framework testing

- pytest: LangGraph routing, state transitions, checkpoint replay, tool schemas, MCP failures, SQL/PII restrictions, retries and timeout aborts.
- Jest: agent progress, trace view, MCP failure, human approval and resume states.
- Integration tests use MCP fixtures, so no external agent provider is required.
- Evaluation compares no-agent deterministic fallback against LangGraph and optional specialist agents on routing accuracy, tool reliability, latency and groundedness.

### 7. Multi-agent and A2A extension

MCP and A2A serve different purposes:

- **MCP:** agent-to-tool and agent-to-data-resource access.
- **A2A:** agent-to-agent task delegation across independently deployed or governed boundaries.
- **LangGraph:** in-process stateful orchestration and deterministic control flow.

```mermaid
flowchart LR
    Request[User or operator] --> Gateway[FastAPI orchestration gateway]
    Gateway --> Lang[LangGraph orchestrator]

    Lang --> MCPTools[MCP tool plane]
    MCPTools --> PG[PostgreSQL]
    MCPTools --> Q[Qdrant]
    MCPTools --> BM[BM25]
    MCPTools --> Cite[Citation verifier]

    Lang -->|A2A task, optional| PlanAgent[Query analysis specialist]
    Lang -->|A2A task, optional| ReviewAgent[Domain review specialist]
    Lang -->|A2A task, optional| UpdateAgent[Source update specialist]
    PlanAgent -->|A2A result| Lang
    ReviewAgent -->|A2A result| Lang
    UpdateAgent -->|A2A result| Lang

    Lang --> Risk{Verification and risk policy}
    Risk -->|High risk| Human[Human review]
    Risk -->|Grounded| Compose[Response composer]
    Human --> Compose
    Compose --> Trace[PostgreSQL execution trace]
```

```mermaid
sequenceDiagram
    participant O as LangGraph orchestrator
    participant P as A2A specialist agent
    participant M as MCP tool server

    O->>P: Submit task via A2A Agent Card
    P->>O: Working or input-required
    P->>M: Read-only MCP tool calls
    M-->>P: Typed tool result and evidence
    P->>O: Completed task with artifact and evidence IDs
    O->>O: Verify result and apply policy
    O-->>O: Human review or grounded response
```

### A2A security and lifecycle

- Both agents publish authenticated Agent Cards and supported task schemas.
- A2A tasks carry a correlation ID, tenant/policy scope and source/index versions.
- The A2A server uses task lifecycles and idempotency keys.
- MCP capabilities remain separate and least-privileged; an A2A agent receives no implicit database or source credentials.
- Mutating tasks require explicit approval and an operation-level authorization policy.
- All A2A and MCP calls are included in the React-visible execution trace.
- The deterministic LangGraph/MCP fallback remains the default. A2A specialists are enabled only when an external deployment boundary or independent review domain requires them.

## Production Scalability, Reliability and Security Extension (future)

The MVP topology remains PostgreSQL plus Qdrant with local/managed deployment. The following describes the production tier that is introduced when the measured SLO is exceeded.

```mermaid
flowchart TB
    subgraph Edge[Edge and identity]
        DNS[DNS and global load balancing]
        WAF[WAF and DDoS protection]
        CDN[CDN for React/static assets]
        Gateway[API gateway: OAuth/OIDC, rate limit, TLS]
    end

    subgraph App[Stateless application tier]
        React[React replicas or static CDN]
        API[FastAPI replicas]
        Agent[LangGraph workers]
        Specialist[Optional Google ADK/Strands/A2A specialists]
    end

    subgraph Cache[Latency and throughput]
        Redis[Redis distributed cache]
        Local[In-process bounded cache]
    end

    subgraph Data[Authoritative data tier]
        PGW[(PostgreSQL primary)]
        PGR[(PostgreSQL read replicas)]
        Q[Qdrant replicated collections]
        Obj[(Object storage for snapshots/backups)]
        Vault[Secrets and key management]
    end

    subgraph Async[Decoupled work]
        Queue[RabbitMQ or managed work queue]
        Workers[Ingestion, embedding and evaluation workers]
        DLQ[Retry and dead-letter queues]
    end

    subgraph Ops[Observability and governance]
        Metrics[Metrics and SLO alerts]
        Logs[Structured immutable logs]
        Trace[Distributed tracing]
        Audit[Audit and policy log]
    end

    DNS --> WAF --> CDN
    CDN --> React
    WAF --> Gateway --> API
    API --> Agent
    Agent --> Specialist
    API --> Redis
    API --> Local
    API --> PGW
    API --> PGR
    API --> Q
    Agent --> PGW
    Agent --> Q
    API --> Queue
    Queue --> Workers
    Workers --> PGW
    Workers --> Q
    Workers --> Obj
    Workers -.failure.-> DLQ
    Redis --> API
    Vault --> API
    Vault --> Workers
    API --> Metrics
    Worker[Ingestion worker] --> Logs
    Agent --> Trace
    Workers --> Audit
```

### Scaling and availability

- FastAPI, React edge delivery and agent workers are stateless and scale horizontally.
- PostgreSQL uses pooled connections, read replicas and partition/backup plans. Qdrant collections scale replicas/shards only after load testing.
- HPA or equivalent policies trigger on CPU, memory, queue depth and RPS, with warm-up and scale-down hysteresis.
- API and worker failures use multi-AZ deployment and tested database failover.

```mermaid
sequenceDiagram
    participant G as API gateway
    participant A as FastAPI replica
    participant R as Redis
    participant P as PostgreSQL
    participant Q as Qdrant

    G->>A: Request with idempotency and OIDC identity
    A->>R: Cache lookup
    alt cache hit
        R-->>A: Cached approved result
    else cache miss
        A->>P: Indexed read or connection-pooled query
        A->>Q: Filtered vector search
        P-->>A: Structured evidence
        Q-->>A: Ranked evidence
        A->>R: Store bounded TTL result
    end
    A-->>G: Response with trace and cache status
```

### Resiliency and traffic shaping

- Every external call has a timeout and bounded retry with exponential backoff and jitter.
- MCP, A2A, PostgreSQL, Qdrant and model adapters use circuit breakers and separate bulkheads.
- API gateway quotas, tenant budgets and queue backpressure prevent downstream overload.
- Load shedding activates degraded modes: cache, BM25-only, SQL-only or template-only responses.
- All mutations use idempotency keys and outbox/inbox patterns where cross-system delivery is required.

```mermaid
stateDiagram-v2
    [*] --> Healthy
    Healthy --> Degraded: dependency failure or latency breach
    Degraded --> Healthy: recovery and SLO probe pass
    Healthy --> Shed: traffic above configured limit
    Shed --> Healthy: queue and RPS stabilize
    Degraded --> Isolated: circuit breaker opens
    Isolated --> Degraded: probe succeeds
```

### Security and data governance

- OAuth/OIDC secures people and workload identities; RBAC/ABAC applies to every API, MCP and A2A operation.
- TLS 1.3, AES-256/platform-equivalent encryption, Vault/Secrets Manager and key rotation are mandatory.
- WAF, DDoS protection, schema validation and SQL allow-lists protect the public edge and agent tools.
- CI scans dependencies and images, signs artifacts and requires immutable policy/audit logs.
- PII, residency and retention rules apply in PostgreSQL, Qdrant payloads, Redis and object storage.
- PostgreSQL and source snapshots use RPO/RTO backups, restore drills and failover runbooks.

### Observability and operations

- Emit OpenTelemetry traces across API, LangGraph, MCP, A2A, PostgreSQL, Qdrant and queue workers.
- Dashboard and alert SLOs for p95/p99, availability, queue age, stale index/source age, cache hit rate, error rate and model cost.
- Track correctness and safety metrics independently of infrastructure metrics.
- Runbooks cover failover, restore, poison-queue handling, cache stampede, index rollback and credential compromise.

### Maintainability and FinOps

- Version FastAPI schemas, event contracts, MCP tools, A2A Agent Cards and database migrations.
- CI/CD promotes infrastructure and application artifacts only after unit, integration, contract, browser, security and evaluation gates pass.
- Autoscale workers and model replicas; use hot/warm/cold storage and cost-aware Qdrant/PostgreSQL retention.
- Enforce AI/API budgets and report cost per 1K answers, ingestion documents and index updates.

### Production acceptance gates

- Load test at 2x forecast peak RPS and concurrent agents.
- Demonstrate p95/p99 targets, cache behavior and graceful degraded mode.
- Demonstrate one replica failure, one dependency failure and database/queue recovery.
- Verify RTO/RPO through restore testing.
- Pass WAF, dependency, image, IAM, SSRF, SQLi, prompt-injection and PII leakage tests.
- Verify index promotion, rollback and source snapshot integrity.

## Queue architecture reassessment: Open Casebook

**Production broker recommendation:** RabbitMQ primary; Kafka optional for replay and corpus-event fan-out

```mermaid
flowchart LR
    Source[Open Casebook source or API event] --> Producer[FastAPI or scheduler producer]
    Producer --> Choice[RabbitMQ primary; Kafka optional for replay and corpus-event fan-out]
    Choice --> Task[Ingestion task]
    Choice --> Embed[Embedding task]
    Choice --> Eval[Evaluation task]
    Choice --> Index[Index promotion task]
    Task --> PG[(PostgreSQL)]
    Task --> Obj[(Object snapshot)]
    Embed --> Q[(Qdrant)]
    Eval --> PG
    Index --> Q
    Task -.retry.-> DLQ[Dead-letter queue]
    Embed -.retry.-> DLQ
    Eval -.retry.-> DLQ
    Index -.retry.-> DLQ
```

### Broker decision

Low-volume, scheduled CAP/CourtListener updates do not justify Kafka operational cost. RabbitMQ or a managed work queue provides durable acknowledgement and fan-out for parsing, embedding and index promotion. Kafka becomes useful if source changes must be replayed by several consumers or if ingestion grows into a continuous corpus event platform.

### Operational contracts

- Use `source_id`, `snapshot_id`, `job_id`, `idempotency_key` and `correlation_id` in every task.
- The MVP can use a local Celery/RQ/faststream-compatible worker; the production adapter may be Kafka or RabbitMQ without changing job schemas.
- At-least-once delivery is the baseline. PostgreSQL transaction/outbox state and idempotent upserts prevent duplicate chunks or publications.
- Preserve source and index versions: a task must never mutate a currently active collection in place.
- Track queue lag, oldest message, retry count, dead-letter count, worker utilization and source freshness.
- Scale workers by queue depth and embedding/Qdrant workload, not only CPU.

### Why not the alternative by default

Kafka adds partitions, replay and consumer-group complexity, but a RabbitMQ task exchange is easier to operate for periodic bulk ingestion. SQS is a cloud alternative if the deployment is fully AWS-managed.

## MVP Agentic Runtime: LangGraph, Ollama, Google ADK and Strands

The MVP adds real agent behavior through a bounded LangGraph runtime, while preserving the deterministic retrieval, SQL and evidence engines.

### Runtime stack

| Component      | MVP choice                                                 | Production extension                                                        |
| -------------- | ---------------------------------------------------------- | --------------------------------------------------------------------------- |
| Orchestrator   | LangGraph graph, Pydantic state and PostgreSQL checkpoints | queue-backed LangGraph workers and resumable distributed execution          |
| Local model    | Ollama quantized instruct/VLM model                        | model gateway, canary routing and hosted/Bedrock models                     |
| Google adapter | Optional Google ADK specialist adapter                     | independently deployed ADK/A2A specialist for vision or Google-hosted model |
| AWS adapter    | Optional AWS Strands specialist adapter                    | independently deployed Strands/A2A specialist using Bedrock and AWS IAM     |
| Tool plane     | In-process or local MCP servers                            | authenticated network MCP servers with least privilege                      |
| State          | PostgreSQL                                                 | PostgreSQL plus Redis cache and distributed trace storage                   |

### Project specialist design

Use Planner -> Retriever -> Authority -> Evidence -> Safety. The roles are LangGraph nodes for the MVP and may become A2A services only after the production deployment boundary is justified.

### MVP agent state

```python
class AgentState(BaseModel):
    request_id: str
    tenant_id: str
    user_text: str
    route: Literal["document", "structured", "graph", "vision", "mixed", "refuse"]
    entities: dict[str, Any]
    evidence_ids: list[str]
    tool_calls: list[ToolCall]
    citations: list[Citation]
    agent_results: dict[str, dict[str, Any]]
    safety_status: Literal["approved", "review", "refused"]
    model_mode: Literal["none", "ollama", "adk", "strands"]
    trace_id: str
```

### Ollama provider adapter

```python
class ModelProvider(Protocol):
    async def complete(self, prompt: str, schema: type[BaseModel]) -> BaseModel: ...


class OllamaProvider:
    async def complete(self, prompt: str, schema: type[BaseModel]) -> BaseModel:
        # Use the Ollama API, validate JSON against the Pydantic schema,
        # enforce timeout and return a retryable provider error on failure.
        ...


class TemplateProvider:
    async def complete(self, prompt: str, schema: type[BaseModel]) -> BaseModel:
        # Deterministic fallback implementing the same output contract.
        ...
```

Provider priority in the implemented MVP is **OpenRouter -> Ollama -> template**.
OpenRouter is an OpenAI-compatible hosted endpoint, so adding it required no change to
the agent graph: `LLMProvider` selects a transport and returns the same typed result.
`model_mode` in the API trace records which provider served the request
(`openrouter:<model>`, `ollama:<model>` or `template-only`), which is what makes the
provider comparison in the evaluation report meaningful.

Any hosted provider must be behind the same `LLMProvider` boundary; do not let a
vendor SDK leak into the agent nodes. LLM synthesis output is accepted only when it
names one of the retrieved citations, otherwise the grounded template answer is used.

### LangGraph implementation topology

```mermaid
flowchart TB
    UI[React] --> API[FastAPI]
    API --> Lang[LangGraph runtime]

    Lang --> Guard[Safety guard node]
    Guard --> Plan[Planning specialist node]
    Plan --> State{Typed route state}

    State --> Document[Document retrieval subgraph]
    State --> Structured[Structured SQL subgraph]
    State --> Graph[Graph traversal subgraph]
    State --> Vision[Vision subgraph when applicable]

    Document --> MCPD[MCP BM25/Qdrant]
    Structured --> MCPS[MCP PostgreSQL]
    Graph --> MCPG[MCP graph]
    Vision --> Model[Ollama VLM or Google ADK adapter]

    MCPD --> Merge[Evidence merge and ranking]
    MCPS --> Merge
    MCPG --> Merge
    Model --> Merge

    Merge --> Verify[Evidence verification node]
    Verify --> Domain[Domain safety node]
    Domain -->|review/refuse| Human[Human review]
    Domain -->|approved| Answer[Grounded response node]
    Human --> Answer

    Answer --> PG[(PostgreSQL checkpoint and trace)]
    Answer --> Cache[(Redis validated plan/cache)]

    Lang -.optional.-> Strands[AWS Strands adapter]
    Lang -.optional.-> ADK[Google ADK adapter]
    Strands -.A2A external boundary.-> Lang
    ADK -.A2A external boundary.-> Lang
```

### Agent and MCP sequence

```mermaid
sequenceDiagram
    participant U as React
    participant API as FastAPI
    participant LG as LangGraph
    participant O as Ollama provider
    participant MCP as MCP servers
    participant E as Evidence agent

    U->>API: Question and project context
    API->>LG: AgentState from request
    LG->>O: Generate typed plan or return template fallback
    O-->>LG: Plan JSON validated by Pydantic
    LG->>MCP: Invoke retrieval and SQL tools
    MCP-->>LG: Typed results and evidence IDs
    LG->>E: Merge evidence and verify claims
    E-->>LG: Verified/unsupported claim set
    LG->>LG: Safety, citation and policy decision
    LG-->>U: Answer, trace or human review
```

### Adapter implementation

- A provider-neutral `AgentAdapter` interface exposes `execute(task, state, evidence_ids, timeout)` and returns a typed `AgentResult`.
- The Ollama adapter is local and default in the MVP.
- The Google ADK adapter is disabled unless a selected Google model or vision capability passes a benchmark and MCP/A2A compliance test.
- The AWS Strands adapter is disabled in the laptop MVP and enabled for AWS-managed production specialists.
- External adapters receive evidence IDs and policy scope, not broad database credentials.

### Agentic reliability

- Every LangGraph node has timeout, retry and circuit-breaker policy.
- Tool calls are capped and every state transition is checkpointed.
- Ollama outputs are JSON schema validated before leaving the provider boundary.
- Unsupported evidence and malformed provider output trigger template degradation.
- Human review is a checkpoint node; a resumed run retains the original evidence and index version.

### Agentic testing

- pytest: Pydantic state, LangGraph routing, Ollama mock/failure, ADK/Strands adapter contracts, MCP schemas, checkpoint resume and safety escalation.
- Jest: agent mode indicator, planning state, evidence trace, provider fallback, human review and A2A unavailable states.
- Load tests measure graph step latency, provider latency, tool latency, p95/p99 end-to-end latency and retry behavior.
- Evaluation compares no-agent, rules, LangGraph+Ollama and optional ADK/Strands adapters on correctness, grounding, route accuracy and cost.
