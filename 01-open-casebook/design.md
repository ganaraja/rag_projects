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
| Dense retrieval    | Qdrant CPU                                           | distributed vector database             |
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
| Qdrant                     | index build, update, reload and invalid IDs                     |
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
