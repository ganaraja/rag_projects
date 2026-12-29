# Stack Overflow Oracle — MVP Architecture and Production Design

Status: Proposed for review
Implementation: Not started
Scope: Fast, code-aware Stack Overflow retrieval with PostgreSQL, Qdrant, React and FastAPI.

## 1. Design Goals

1. Put the correct accepted or canonical answer first for exact, conceptual and version-specific questions.
2. Keep exact errors on the BM25 path and semantic concepts on the dense path.
3. Combine recency, accepted-answer status, vote quality and cross-encoder scores.
4. Return verbatim code with Stack Overflow attribution and CC BY-SA notices.
5. Continuously ingest dump updates and publish validated Qdrant collections.
6. Extrapolate the 20K-question MVP to the 23M-question production corpus.

## 2. MVP Scope

- About 20K questions, 35K answers and 40–60K code/text chunks.
- Languages: Python, JavaScript, Java, C#, C++, Go and Rust.
- 30–50 labelled queries covering exact errors, concepts, versions and frameworks.
- Target: 200 ms p95 for the MVP and a measurable rank/scrolling-time improvement.

## 3. System Context

```mermaid
flowchart LR
    Developer[Developer or IDE] --> UI[React search UI]
    UI --> API[FastAPI]
    API --> Router[Intent and language router]
    Router --> BM25[BM25 sparse search]
    Router --> Dense[Qdrant dense search]
    BM25 --> RRF[RRF fusion]
    Dense --> RRF
    RRF --> Meta[Recency/quality scoring]
    Meta --> Rerank[Cross-encoder rerank]
    Rerank --> Verifier[Code citation and secret verifier]

    Scheduler[Dump scheduler] --> Stream[Stream XML parser]
    Stream --> PG[(PostgreSQL metadata)]
    Stream --> Chunk[Question/answer/code chunker]
    Chunk --> Q[(Qdrant collections)]
    Chunk --> BM25
```

## 4. Continuous Pipeline

```mermaid
sequenceDiagram
    participant S as Scheduler
    participant D as Stack Exchange Adapter
    participant P as Streaming Parser
    participant PG as PostgreSQL
    participant Q as Qdrant
    participant E as Evaluator

    S->>D: Check snapshot and cursor
    D->>P: Stream Posts.xml and duplicate links
    P->>PG: Idempotent upsert posts, answers and tags
    P->>P: Extract code, prose and accepted answers
    P->>Q: Embed candidate chunks
    P->>PG: Build dedupe and structured metadata
    PG->>E: Run regression query set
    Q->>E: Run retrieval modes
    E-->>S: Promote or reject candidate release
```

## 5. React Frontend

Views: search, answer/code card, duplicate redirect, retrieval lab, SQL structured view, cost calculator and update status.

Jest coverage:

- exact-error, conceptual and version query states;
- code snippet verbatim rendering;
- attribution/licence footer;
- secret redaction;
- answer rank and obsolete badge;
- structured SQL result and mixed-route view;
- loading, no-result, abstention and API error states.

## 6. FastAPI Backend

PostgreSQL tables: posts, answers, tags, comments, chunks, duplicate_links, ingest_jobs and index_versions.

Ports: source adapter, chunker, sparse retriever, Qdrant retriever, reranker, SQL planner, guardrails and evaluator.

pytest increments cover XML streaming, HTML/code extraction, duplicate mappings, recency scoring, BM25/dense/RRF behavior, reranking, secret redaction and grounding.

## 7. Retrieval Flow

```mermaid
sequenceDiagram
    participant U as React
    participant A as FastAPI
    participant R as Router
    participant B as BM25
    participant V as Qdrant
    participant F as RRF
    participant X as Reranker

    U->>A: Query, language and framework
    A->>R: Classify error/concept/version/structured
    R->>B: Top-20
    R->>V: Top-20
    B-->>F: Sparse ranking
    V-->>F: Dense ranking
    F-->>X: Fused top-20
    X-->>U: Ranked answer/code cards
```

## 8. Structured and Grounding Bridge

Use template-based SQL for date, tag, language, score and duplicate questions. SQL is read-only and parameterised. Hybrid queries prefilter candidates with SQL, then rank text/code in Qdrant and BM25.

The response guardrail rejects made-up code and verifies every snippet as a substring of a retrieved post. Every answer has author, URL and CC BY-SA attribution.

## 9. Deployment

Laptop: Docker Compose runs PostgreSQL and Qdrant; FastAPI and React run natively. Production uses managed PostgreSQL and replicated Qdrant, object storage and queued ingestion workers.

## 10. Testing and Delivery

- Pytest unit/integration/evaluation suites and clean fixture dumps.
- Jest component and page tests.
- Evaluate MAP/MRR/NDCG, duplicate detection and 200 ms p95.
- Phases: parser, PostgreSQL, BM25, Qdrant, cascade, guardrails, pipeline and demo.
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
## Queue architecture reassessment: Stack Overflow Oracle

**Production broker recommendation:** RabbitMQ primary for task jobs; Kafka optional only for replayable community-event streams

```mermaid
flowchart LR
    Source[Stack Overflow Oracle source or API event] --> Producer[FastAPI or scheduler producer]
    Producer --> Choice[RabbitMQ primary for task jobs; Kafka optional only for replayable community-event streams]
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

The primary workload is a large batch dump plus occasional incremental post updates. RabbitMQ is sufficient for durable parsing, embedding and re-ranking jobs. Kafka is justified only for a live multi-consumer community-event feed or replayable post/version stream.

### Operational contracts

- Use `source_id`, `snapshot_id`, `job_id`, `idempotency_key` and `correlation_id` in every task.
- The MVP can use a local Celery/RQ/faststream-compatible worker; the production adapter may be Kafka or RabbitMQ without changing job schemas.
- At-least-once delivery is the baseline. PostgreSQL transaction/outbox state and idempotent upserts prevent duplicate chunks or publications.
- Preserve source and index versions: a task must never mutate a currently active collection in place.
- Track queue lag, oldest message, retry count, dead-letter count, worker utilization and source freshness.
- Scale workers by queue depth and embedding/Qdrant workload, not only CPU.

### Why not the alternative by default

Kafka provides replay and high-volume throughput, but it is disproportionately complex for a one-off dump and a 20K-document demo.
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

Use Planner -> Retriever -> Re-ranker -> Evidence -> Safety. The roles are LangGraph nodes for the MVP and may become A2A services only after the production deployment boundary is justified.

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
