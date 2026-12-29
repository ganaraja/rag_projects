# Clinical Trial Matchmaker — MVP Architecture and Production Design

Status: Proposed for review
Implementation: Not started
Scope: Synthetic-patient trial matching with conservative eligibility verdicts.

## 1. Design Goals

1. Convert synthetic EHR notes into provenance-backed patient profiles.
2. Parse trial inclusion/exclusion criteria into testable atoms.
3. Combine semantic and structured retrieval with conservative eligibility logic.
4. Never mark a missing decisive criterion eligible.
5. Continuously refresh ClinicalTrials.gov snapshots and trial criteria.

## 2. MVP Scope

- 2,000–3,000 recruiting oncology trials.
- Trial A–D fixtures, Mary and approximately 30 synthetic patients.
- 30 synthetic golden patients and 50+ routing/retrieval items.
- Target 100% eligible-trial recall and 0% false-positive Likely Eligible verdicts.

## 3. Architecture

```mermaid
flowchart LR
    Clinician[Trial coordinator] --> UI[React matching UI]
    UI --> API[FastAPI]
    API --> Extractor[EHR profile parser]
    Extractor --> Profile[Canonical patient profile]
    Profile --> Router[Patient/structured/document router]
    Router --> BM25[Trial BM25]
    Router --> Vector[Qdrant trial atoms]
    Router --> SQL[(PostgreSQL trial DB)]
    BM25 --> Union[Candidate union and RRF]
    Vector --> Union
    SQL --> Union
    Union --> Engine[Eligibility engine]
    Engine --> Verdict[Eligible/ineligible/review verdict]
```

## 4. Continuous Pipeline

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant C as ClinicalTrials.gov Adapter
    participant P as Trial Parser
    participant PG as PostgreSQL
    participant Q as Qdrant
    participant E as Regression Engine

    S->>C: Fetch snapshot or changed records
    C->>P: Parse trial criteria and locations
    P->>PG: Upsert trials and criterion atoms
    P->>Q: Embed trial and criterion text
    PG->>E: Run synthetic patient suite
    Q->>E: Run candidate recall suite
    E-->>S: Promote or quarantine snapshot
```

## 5. Eligibility Engine

Verdicts: Likely Eligible, Ineligible or Requires Oncologist Review.

- A triggered exclusion or unmet inclusion is Ineligible.
- A missing decisive criterion is Requires Oncologist Review.
- Dates and lab thresholds are computed explicitly.
- Every verdict links to criterion text and patient evidence.

## 6. React and FastAPI

React views: EHR input/profile editor, candidate funnel, verdict cards, criterion evidence, what-if editor and evaluation scoreboard.

FastAPI routes: `/profiles/parse`, `/match`, `/trials/{nct_id}`, `/structured/query`, `/evaluation/latest` and `/ingestion/jobs/{job_id}`.

pytest covers NER, negation, temporal washout, stage/mutation/lab logic, unknown criteria, SQL allow-listing, candidate recall and Mary A/B/C/D fixtures.

Jest covers profile parsing states, live what-if edits, review flag, ineligible concealment, citation expansion and persona disclaimers.

## 7. Testing and Safety

Use only synthetic/de-identified patients. Add PII/prohibited real-patient guardrails and a persistent clinical decision-support banner.

## 8. Deployment and Delivery

Docker Compose runs PostgreSQL and Qdrant. Production uses managed PostgreSQL/Qdrant, partitioned trial updates and queue workers. Delivery moves through fixtures, parsers, indexes, eligibility engine, SQL/router, UI and continuous snapshots.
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
        Queue[RabbitMQ]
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
## Queue architecture reassessment: Clinical Trial Matchmaker

**Production broker recommendation:** RabbitMQ primary for snapshot and eligibility jobs

```mermaid
flowchart LR
    Source[Clinical Trial Matchmaker source or API event] --> Producer[FastAPI or scheduler producer]
    Producer --> Choice[RabbitMQ primary for snapshot and eligibility jobs]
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

ClinicalTrials.gov snapshots arrive periodically and matching runs interactively. RabbitMQ can isolate trial parsing, criterion normalization and embedding work while preserving a low operational footprint.

### Operational contracts

- Use `source_id`, `snapshot_id`, `job_id`, `idempotency_key` and `correlation_id` in every task.
- The MVP can use a local Celery/RQ/faststream-compatible worker; the production adapter may be Kafka or RabbitMQ without changing job schemas.
- At-least-once delivery is the baseline. PostgreSQL transaction/outbox state and idempotent upserts prevent duplicate chunks or publications.
- Preserve source and index versions: a task must never mutate a currently active collection in place.
- Track queue lag, oldest message, retry count, dead-letter count, worker utilization and source freshness.
- Scale workers by queue depth and embedding/Qdrant workload, not only CPU.

### Why not the alternative by default

Kafka adds no benefit unless trial updates are continuous and consumed by several independent clinical services.
