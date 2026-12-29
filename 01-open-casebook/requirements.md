# The Open Casebook — Requirements

Source: `rag-capstone-projects.pdf`, pp. 15–27 ("The Open Casebook").
Scope in the brief: **retrieval fundamentals only**. No GraphRAG, no derivative artifacts, no Text-to-SQL.

---

## 1. Vision

Legal aid lawyers, solo practitioners and law students cannot afford Westlaw or LexisNexis. They need to find relevant, binding precedent in minutes, not hours.

The Open Casebook is a RAG system over free, public-domain U.S. case law (Harvard Caselaw Access Project). It focuses on Illinois state courts and the Seventh Circuit / N.D. Ill. It returns verifiable, fully cited precedents.

**Representative query (acceptance anchor):**

> "I have a tenant in a Chicago apartment who refuses to pay rent because the heating is broken. The landlord claims the tenant breached the lease; the tenant claims the landlord breached the duty of habitability. What Illinois cases apply?"

## 2. Users and Constraints

| Item          | Requirement                                                                                   |
| ------------- | --------------------------------------------------------------------------------------------- |
| Primary user  | Legal aid lawyer with ~30 minutes before a court appearance                                   |
| Jurisdiction  | Illinois (Cook County focus); extensible to others                                            |
| Courts        | Illinois Supreme Court, Illinois Appellate Court, Cook County Circuit, 7th Circuit, N.D. Ill. |
| Authority     | Binding (Illinois, 7th Cir. for federal) must rank above persuasive (out-of-state)            |
| Currency      | Prefer recent law; flag old cases that may be superseded                                      |
| Verifiability | Every case shown carries full citation, year, court and a link to the source text             |

---

## 3. MVP (laptop-demoable, investor and customer ready)

### 3.1 MVP goal

A 5–10 minute live demo, **fully offline-capable on a single laptop (16 GB RAM, no GPU)**. A non-lawyer audience can see these four things:

1. A plain-English legal question returns the right Illinois cases in under 2 seconds.
2. Keyword-only search misses cases that the hybrid search finds.
3. Binding Illinois authority appears first, with verifiable citations.
4. The system measurably beats a plain keyword search, shown on a live scoreboard.

### 3.2 MVP data scope

| Item            | MVP                                                                                                                                           | Full capstone  |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | -------------- |
| Corpus          | **~5,000–10,000 Illinois cases**, focused on housing, landlord/tenant, contract and consumer law, plus ~500 Seventh Circuit / N.D. Ill. cases | ~220,000 cases |
| Source          | Harvard CAP bulk data (`static.case.law`, Illinois reporters; the API in the brief may be retired, so use bulk download)                      | Same           |
| Fallback source | CourtListener bulk export (Illinois + 7th Cir.)                                                                                               | Same           |
| Storage         | < 5 GB on disk, committed as a reproducible build script and **not** as raw data                                                              | Larger         |

The demo subset must be pre-built so the demo needs **no network** beyond an optional LLM.

### 3.3 MVP functional requirements

**Ingestion and chunking**

- **FR-1** A script downloads and filters cases by jurisdiction, date (>= 1900) and subject area. It extracts case ID, citation, court, date, text, classification and jurisdiction.
- **FR-2** Structure-aware chunking splits opinions into headnote, facts, holding, reasoning and dissent. A heuristic or regex plus an LLM fallback is acceptable.
  - Reasoning is split into ~1000-token chunks with 200-token overlap.
  - Facts are split if they exceed 2000 tokens.
- **FR-3** Every chunk stores this metadata: `case_id`, `citation`, `court`, `date`, `section_type`, `jurisdiction`, `subject_area[]`, `headnote`.

**Indexing**

- **FR-4** The sparse index is BM25 (`rank_bm25`, or Tantivy/Whoosh for speed). Boost the citation and holding fields.
- **FR-5** The dense index is Qdrant local service, built from a CPU-friendly open model:
  - Default: `BAAI/bge-small-en-v1.5` or `all-MiniLM-L6-v2`.
  - Compare against LegalBERT (`zlucia/legalbert`) or OpenAI `text-embedding-3-large` as an optional model.
- **FR-6** Matryoshka dimensions are supported. Use a Matryoshka-capable model (e.g. `nomic-embed-text-v1.5`, or OpenAI `text-embedding-3-*` with `dimensions=`). Build indexes at **256 / 512 / 1024** dimensions, and at 1536 only if the model supports it.

**Retrieval pipeline (cascade)**

- **FR-7** BM25 returns top-20.
- **FR-8** Dense search returns top-20 (default 1024-dim, or the model's native size).
- **FR-9** Reciprocal Rank Fusion with k=60 merges the two lists.
- **FR-10** A cross-encoder re-ranks the fused top-20. Use a small CPU-viable model, e.g. `cross-encoder/ms-marco-MiniLM-L-6-v2` or `BAAI/bge-reranker-base`. Do not use `qnli-deberta-large`.
- **FR-11** Authority-aware re-weighting applies after re-ranking:
  - Boost binding courts (Illinois courts, 7th Cir.).
  - Mildly boost recency.
  - Demote out-of-state cases to "persuasive".
  - Show the weights in the UI.

**Query and response**

- **FR-12** Request-side guardrail: reject off-topic, non-legal or adversarial queries (e.g. a prompt-injection attempt, "write me a poem") with a polite message before retrieval.
- **FR-13** Basic query transformation: query rewriting or HyDE through an LLM (local via Ollama, or API). It must be switchable so its lift can be measured.
- **FR-14** Results are shown as case cards with:
  - the full citation, court, year and a "Binding / Persuasive" badge;
  - the matched section type (Holding, Reasoning, etc.);
  - the matched text with the key passage highlighted;
  - a link to the source on case.law.
- **FR-15** An optional grounded summary ("Answer") is generated from retrieved chunks only.
  - Every sentence carries a `[n]` citation to a retrieved chunk.
  - The system refuses to answer when evidence is insufficient: "No sufficiently relevant Illinois authority found."
- **FR-16** Response-side guardrail: no case name or citation may appear in the output unless it exists in the retrieved set. This prevents hallucinated citations.

**The Retrieval Laboratory (the demo centerpiece)**

- **FR-17** A UI tab (Streamlit or Gradio) runs a query through four modes side by side:
  1. BM25
  2. Dense
  3. Hybrid (RRF)
  4. Hybrid + cross-encoder
- **FR-18** A UI tab shows a stored **Matryoshka Pareto chart**: MAP@10 vs latency vs index size at each dimension.
- **FR-19** A UI tab shows a stored **chunking comparison**: fixed-512 vs semantic vs structure-aware.

### 3.4 MVP evaluation requirements

Scaled-down versions of the five experiments in the brief. All must run from one command, e.g. `make eval`, and produce a markdown and PNG report.

| Item             | MVP target                                                                                                                                                      |
| ---------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Test queries     | **20 queries** (as in the brief): housing, contracts, family, consumer, premises liability. Pillar 5 asks for a 50+ query set, so stretch to 50 if time allows. |
| Relevance labels | 0–3 scale. Seed with LLM-as-judge on the top-20 pooled results, then **spot-check at least 5 queries by hand**. State this limitation openly in the report.     |
| Metrics          | MAP@10, NDCG@10, Recall@20 (Recall@100 is a stretch goal), MRR, per-stage latency                                                                               |
| Experiment 1     | Matryoshka 256/512/1024: MAP@10, latency, bytes/vector                                                                                                          |
| Experiment 2     | BM25 vs dense: identify at least 2 queries where each wins                                                                                                      |
| Experiment 3     | Hybrid RRF vs each alone: report the improvement factor                                                                                                         |
| Experiment 4     | Re-ranker lift on MAP@10 and re-rank latency for 20 candidates                                                                                                  |
| Experiment 5     | Three chunking strategies compared on MAP@10, average chunk size, chunks per case                                                                               |
| Faithfulness     | If the answer generator is built: percentage of sentences with a valid citation, and citation-existence rate                                                    |
| Honesty          | `FAILURES.md` lists at least 5 failing queries with a diagnosis                                                                                                 |

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                                         |
| ----- | ----------------------------------------------------------------------------------------------------------------------------------- |
| NFR-1 | Runs on macOS/Linux, CPU only, 16 GB RAM, with no paid service required. LLM features degrade gracefully when no LLM is configured. |
| NFR-2 | Hybrid retrieval plus re-ranking has end-to-end p95 latency **< 2 s** at MVP scale (re-ranking 20 candidates on CPU < 1 s).         |
| NFR-3 | One-command setup (`make setup`, `make index`, `make demo`) with pinned dependencies.                                               |
| NFR-4 | Deterministic and reproducible: fixed seeds, versioned config, cached embeddings.                                                   |
| NFR-5 | Total index and build time on a laptop < 60 minutes.                                                                                |
| NFR-6 | Public-domain data only. No PII beyond what appears in published opinions.                                                          |
| NFR-7 | A visible disclaimer: "Research aid, not legal advice. Verify all citations."                                                       |

### 3.6 MVP demo script (acceptance test)

1. **Hook:** ask the representative heating / habitability query. Cases appear with binding badges and citations in under 2 seconds.
2. **Why hybrid:** ask "What happens when a landlord doesn't fix broken heating?" BM25 misses cases that use "duty to repair" or "habitability", while dense finds them.
3. **Why keywords still matter:** search an exact citation or a rare term. BM25 wins and dense drifts.
4. **Authority:** show a New York case demoted to "persuasive" while an Illinois appellate case is ranked first.
5. **Guardrails:** type a prompt-injection or off-topic query and show it blocked. Then show the fabricated-citation check.
6. **Scoreboard:** show the MAP@10 comparison (BM25 → dense → hybrid → hybrid + reranker) and the Matryoshka Pareto chart.
7. **Close:** state the cost per query (~$0 locally) and the path to 220k cases.

### 3.7 MVP definition of done

- [ ] Demo runs end to end offline on a laptop from a clean clone, using the 3 setup commands.
- [ ] All 4 retrieval modes are comparable side by side in the UI.
- [ ] Hybrid + re-rank MAP@10 beats BM25-only on the 20-query set, **or** the report honestly explains why not.
- [ ] Matryoshka, chunking and re-ranker experiments each have a table, a chart and a one-paragraph conclusion.
- [ ] Guardrails (request side and fabricated-citation check) are demonstrated.
- [ ] `FAILURES.md` and the labeling limitations are documented.
- [ ] A 2-minute screen recording backs up the live demo.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus

- All Illinois state decisions from 1900 on (~180k) plus 7th Cir. and N.D. Ill. (~40k), about 220k cases.
- Citing/cited relationships kept as metadata.

### 4.2 Retrieval architecture (Pillar 1)

- Structure-aware chunking (headnote / facts / holding / reasoning / dissent).
- Compare at least two embedding models, e.g. `text-embedding-3-large` vs LegalBERT and a general open model. Report the domain quality.
- Matryoshka dimensions 256 / 512 / 1024 / 1536 over the full corpus.
- Hybrid BM25 + dense with RRF (k=60), followed by cross-encoder re-ranking.
- Vector store: Qdrant.

### 4.3 Knowledge enrichment (Pillar 2)

- The brief explicitly excludes GraphRAG and derivative artifacts. The five-pillar rule still expects at least one enrichment technique.
- **Open item to confirm with the course team:** a lightweight RAPTOR-style case-level summary is the natural choice if required.

### 4.4 Query and response intelligence (Pillar 3)

- Query transformation (rewrite / HyDE / decomposition), measured against the raw query.
- Request-side and response-side guardrails.
- Grounded answers with citations, and faithfulness checking (LLM-as-judge or NLI).

### 4.5 Structured bridge (Pillar 4)

- The brief states "no Text2SQL" for this project. Case metadata (court, date, subject, citations) can still back a structured filter or router. Confirm the requirement with the instructors.

### 4.6 Evaluation (Pillar 5)

- 20-query lab set from the brief, extended to **50+** held-out queries.
- Expert relevance labels (0–3) on the top-100 per query by law students or lawyers.
- Metrics: MAP@10/20, NDCG@10, Recall@100, MRR, latency, **Citation Consistency**. The last checks whether cases citing the top result also return relevant results.
- Faithfulness score, human rubric on 20+ queries, ablation study (remove re-ranking / hybrid / query transformation / structure-aware chunking), and failure analysis.

### 4.7 Expected findings to confirm or refute

- A Pareto curve in which 256-dim is ~3–5x faster than 1536-dim at lower MAP@10, with ~1024-dim as the sweet spot.
- BM25 wins on exact terms and citations. Embeddings win on paraphrase and principle-based queries.
- Hybrid > either alone. Cross-encoder re-ranking adds roughly a high-single-digit MAP@10 lift.
- Structure-aware chunking > semantic > fixed-size.

---

## 4.8 Agentic orchestration and MCP

Every MVP must use the retrieval pipeline as a deterministic core, not as an unbounded autonomous agent. Agents may plan, route and compose results only through allowlisted tools and typed outputs.

### Framework assessment

| Framework              | Fit for this use case                                                                                                                                                                                    | MVP recommendation                                                                                              |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| **LangGraph**          | Strongest fit for stateful, branchable and resumable RAG workflows. It supports explicit graph state, checkpoints, retries, human-in-the-loop review and deterministic test fixtures.                    | **Primary orchestrator** for query routing, document/SQL fusion, guardrails and evidence generation.            |
| **Google ADK**         | Good fit for structured multi-agent systems and tool-calling, especially in a Google-hosted ecosystem. Its usability depends on the deployed model/provider and MCP compatibility in the target release. | Optional for a specialist subagent pattern or a Gemini/Vision deployment.                                       |
| **AWS Strands Agents** | Good fit for model-led tool loops and AWS-native operations such as Bedrock, Lambda, IAM and CloudWatch.                                                                                                 | Optional for AWS-hosted production; keep orchestration logic in a framework-adapter interface to avoid lock-in. |

**Recommended combination:** use **LangGraph as the primary state machine** for predictable retrieval and safety behavior. Add **Google ADK or Strands only as a replaceable specialist-adapter layer** where their ecosystem integration provides clear value. Do not require all three in the MVP.

### Agent roles

- **Router agent:** classifies document, structured, graph or mixed intent and creates a typed execution plan.
- **Retrieval agents:** invoke BM25, Qdrant and PostgreSQL tools; these agents do not generate final legal conclusions.
- **Evidence agent:** verifies citations and blocks claims not present in retrieved sources.
- **Update agent:** discovers source changes, builds candidate indexes and requests publication approval.
- **Guardrail agent:** handles request/response policy checks and abstention.
- **Human-review node:** pauses high-risk or low-confidence answers for an approved operator.

### MCP requirements

- Expose PostgreSQL, Qdrant, BM25, source-ingestion, citation-verification, evaluation and re-index tools through MCP servers.
- MCP tools must use explicit JSON schemas, typed results and operation identifiers.
- Read-only tools use least-privilege identities. SQL tools expose SELECT-only templates and reject arbitrary DDL/DML.
- MCP resources must include source snapshot, index version and retrieval trace metadata.
- MCP tool calls are logged with request ID, tool name, arguments, result status and latency.
- The MVP can run MCP servers locally or in-process; production moves them to authenticated network endpoints.

### Agent state and control

- Store graph state as Pydantic models, not free-form prompt text.
- Persist checkpoints in PostgreSQL for resume, audit and replay.
- Bind every agent action to a trace and evidence record.
- Cap tool calls, retries and total latency per run.
- Render an execution trace in the React UI for operators.

### Multi-agent and A2A requirements

Use a small, bounded multi-agent architecture. A2A is for collaboration **between autonomous or independently deployed agents**. It is not a replacement for MCP: MCP exposes tools and data resources; A2A exchanges tasks, capabilities and results between agents.

- The MVP should use one primary **LangGraph orchestrator agent** and specialist agents only where isolation improves correctness or deployment boundaries.
- Suitable specialist agents include a query-analysis agent, retrieval agent, evidence-verification agent, update-monitoring agent and human-review coordinator.
- BM25, Qdrant, PostgreSQL, graph traversal and evaluation remain MCP tools, not A2A services.
- Google ADK agents may use A2A for a specialist Gemini/Vision or hosted review service.
- AWS Strands agents may use A2A when a specialist runs as an independently deployed AWS service.
- Where agents are only LangGraph nodes inside one process, communicate through typed graph state; do not add network A2A overhead.

**A2A protocol requirements:**

- Publish an Agent Card containing name, description, capabilities, authentication method and supported task types.
- Use the A2A task lifecycle: submitted, working, input-required, completed, failed or cancelled.
- Use JSON-schema payloads and typed artifacts for every task, result and error.
- Include correlation ID, source snapshot or index version, evidence IDs, policy scope and expiration in task metadata.
- Authenticate agents and authorize task types per tenant or deployment boundary.
- Keep the human-review agent as a final checkpoint for high-risk or low-confidence work.
- Never allow an A2A agent to bypass MCP read/write restrictions, SQL allow-lists or citation verification.
- Log A2A messages with the execution trace, but redact PII and confidential source text.
- Add retry, timeout, cancellation and idempotency keys. Production can use A2A over authenticated HTTP transport with streaming only when useful.

**Project-specific use:** add an A2A specialist only when the project naturally crosses an external or independently maintained service boundary, for example page-vision analysis, a clinical-review service, an external compliance-monitor or a governed data-warehouse service. The MVP must still pass with A2A disabled.

### MVP test requirements

- pytest for routing decisions, MCP tool schemas, retries, checkpoint resume, guardrails and high-risk abstention.
- Jest for agent progress, trace, human-review and MCP failure states.
- Evaluation must compare deterministic no-agent fallback against LangGraph orchestration and report routing accuracy, latency and tool-call failure rate.

## 4.9 Production scalability, performance, reliability and security enhancements (future)

The MVP is intentionally laptop-sized. The following are **production enhancements**, not requirements for the MVP build. Every production deployment must map these controls to the project's actual load, SLO and risk profile.

### Scalability

- Run FastAPI, React edge delivery and agent workers as stateless services. Store sessions, checkpoints, idempotency keys and caches in Redis/PostgreSQL rather than in process memory.
- Place stateless API and retrieval replicas behind a load balancer. Define Kubernetes HPA or equivalent policies for CPU, memory, queue depth and RPS.
- Account for model warm-up, index cache warm-up and connection startup in scale-out thresholds.
- Use PostgreSQL read replicas for read-heavy workloads. Partition or shard write-heavy datasets only after query and growth analysis; do not add sharding to the MVP without evidence.
- Use RabbitMQ or managed work queue according to the project-specific queue decision below. Consumers must be restart-safe, acknowledged, horizontally scalable and idempotent.
- Qdrant collections, PostgreSQL partitions and source snapshots must support incremental updates without rebuilding the serving corpus.

### Performance and latency

- Define SLOs by phase: p50/p95/p99 retrieval, reranking, agent orchestration, SQL, response composition and total request latency.
- Add CDN caching for React/static assets, Redis/Memcached for repeated metadata/results, and bounded in-process caches for models and config. Document TTL, stale-while-revalidate and invalidation on source/index changes.
- Use PostgreSQL indexes matching the real access patterns, connection pooling and EXPLAIN-based query review. Reject known N+1 patterns and paginate list APIs.
- Batch embedding, source ingestion and re-ranking work where throughput matters. Use compression, pagination and streaming responses to minimize payload and round-trips.
- Preserve a deterministic no-LLM/no-agent fast path for availability and low-latency demonstrations.
- Target the MVP's project-specific latency, but production capacity tests must measure p95/p99 rather than averages.

### Reliability and fault tolerance

- Eliminate API, worker, PostgreSQL and Qdrant single points of failure through multi-AZ replicas, backups and failover. For the MVP, document a single-instance fallback; production must define active-active or active-passive behavior.
- Apply timeouts, bounded retries with exponential backoff and jitter, circuit breakers and bulkheads around PostgreSQL, Qdrant, LLM, MCP and A2A dependencies.
- Add API gateway rate limits, per-user and per-IP quotas, concurrency limits and load-shedding/degraded modes.
- Use idempotency keys for ingestion, mutation and agent tasks. Retry-safe data imports must not duplicate chunks or evidence.
- Automated backups need immutable snapshots and tested restore procedures. Define RTO and RPO per data tier.
- The index promotion process must be atomic: candidate collection, validation and rollback while preserving the current serving index.

### Security and identity

- Use OAuth 2.0/OIDC for users and mTLS or workload identity for service-to-service communication.
- Enforce RBAC/ABAC with least privilege. MCP, A2A, SQL and ingestion identities must receive only their own required capabilities.
- Encrypt TLS 1.3 in transit and AES-256 or platform-equivalent encryption at rest for PostgreSQL, Qdrant, Redis, object storage and backups.
- Store credentials in AWS Secrets Manager, Vault or an equivalent secret manager. Never commit API keys or model credentials.
- Place WAF and DDoS controls at the edge. Validate JSON schemas, URL destinations, file types and SQL/LLM tool inputs; reject SSRF, prompt-injection, SQLi and XSS patterns.
- Scan dependencies and containers, sign images, use non-root runtime users and maintain immutable audit logs for source changes, SQL execution, index promotion and human approvals.

### Maintainability and developer experience

- Use a modular monolith or explicitly bounded services with versioned API and event schemas.
- Maintain backward-compatible API and PostgreSQL migrations, including expand/contract migration patterns.
- Use CI/CD for backend, React, database migrations, MCP/A2A contracts, infrastructure and evaluation fixtures.
- Unit, integration, contract, browser, load and security tests must run automatically; release promotion must require the project evaluation gate.

### Observability and SLOs

- Emit structured logs, RED/USE metrics and OpenTelemetry traces across React/API, LangGraph, MCP, A2A, PostgreSQL, Qdrant and queues.
- Define availability, latency, correctness and safety SLOs. Alert on p95/p99 regressions, queue age, stale indexes, MCP/A2A failures, guardrail rejection anomalies and audit gaps.
- Track ingestion lag, source snapshot age, index age, cache hit rate, retrieval faithfulness and failed/retried operations.

### Cost efficiency and FinOps

- Budget compute, memory, storage, network, model calls and embedding/Qdrant operations separately.
- Use cache hits, batch jobs, autoscaling and hot/warm/cold storage tiers to reduce cost. Quarantine runaway jobs and third-party API usage.
- Track token/API spend per tenant and query, with budgets and rate limits.
- Reproduce cost reports per 1K queries, 1K ingested documents and 1K index operations.

### Data governance and disaster recovery

- Classify content and metadata, and encode residency, retention, PII and licensing rules in source manifests.
- Apply masked or restricted columns and tenant-aware RLS outside the LLM. Redact PII from logs and A2A messages.
- Choose ACID PostgreSQL transactions for authoritative state and explicit idempotent/eventual consistency for source, vector and cache replicas.
- Define RTO/RPO, backup frequency, restore tests and region-failover runbooks for PostgreSQL, Qdrant, Redis/object storage and audit logs.

### Usability and product fit

- Serve cached or partial results and clearly label degraded, stale or offline modes instead of blank failures.
- Localize key workflows and timestamps, and conform to WCAG 2.2 AA for the React interface.
- Every performance, resilience or security control must degrade safely and preserve citations, auditability and the domain-specific disclaimer.

### Production trade-off matrix

| Pillar      | Primary metric                  | Main bottleneck                      | Key lever                                         |
| ----------- | ------------------------------- | ------------------------------------ | ------------------------------------------------- |
| Scalability | max concurrent users / RPS      | Stateful services or database writes | stateless replicas, queues, replicas/partitioning |
| Performance | p95/p99 total latency           | disk, network, model or index hops   | caches, indexes, pooling, batching                |
| Reliability | availability and recovery       | cascading downstream failures        | circuit breakers, multi-AZ, retries, rate limits  |
| Security    | detection and response time     | over-privilege or exposed APIs       | OIDC/mTLS, encryption, WAF, signed images         |
| Operability | lead time and MTTR              | weak observability or coupling       | CI/CD, tracing, SLO alerts, modular boundaries    |
| Cost        | cost per 1K queries/documents   | idle compute and external API usage  | autoscaling, caching, token budgets               |
| Governance  | RTO/RPO and compliance findings | stale or uncontrolled data           | lineage, residency, retention, restore tests      |

## 5. Suggested architecture

```
 case.law bulk data ──► filter/parse ──► structure-aware chunker ──► metadata store (PostgreSQL)
                                                │
                           ┌────────────────────┴───────────────────┐
                           ▼                                        ▼
                    BM25 index                       Dense index (Qdrant, Matryoshka dims)
                           └──────────────┬─────────────────────────┘
 query ─► request guardrail ─► (rewrite/HyDE) ─► RRF fusion ─► cross-encoder ─► authority re-weighting
                                                                            │
                                         grounded answer + citation verifier ─► UI (Streamlit/Gradio)
```

Suggested stack: Python 3.11, `sentence-transformers`, `qdrant-client`, `rank_bm25` or Tantivy, PostgreSQL, Streamlit or Gradio, optional Ollama for the local LLM.

## 6. Datasets and models (from the brief)

- Primary: Harvard Caselaw Access Project (`case.law`), CC0.
- Alternatives: CourtListener bulk data, Justia, Google Scholar Opinions.
- Embeddings: `text-embedding-3-large`, `zlucia/legalbert`, `all-MiniLM-L6-v2`. MVP additions: `bge-small-en-v1.5`, `nomic-embed-text-v1.5`.
- Cross-encoders: `cross-encoder/qnli-deberta-large`, `castorini/rankzilla-qnli-en` for the full run. The MVP uses a lighter MiniLM or bge reranker.
- Vector store: Qdrant.

## 7. Risks and mitigations

| Risk                                                      | Mitigation                                                                    |
| --------------------------------------------------------- | ----------------------------------------------------------------------------- |
| CAP API changes or rate limits                            | Use the bulk download or CourtListener; cache locally                         |
| Opinion section boundaries are not marked in the raw text | Heuristics plus LLM fallback; report the segmentation accuracy on a sample    |
| No expert labels available for the demo                   | LLM-as-judge plus a manual spot-check; disclose the limitation                |
| CPU latency of the re-ranker                              | Re-rank only the top-20; use a small model; measure and report                |
| Legal-advice liability                                    | Disclaimer; citations always link to the source; refuse when evidence is weak |
| "Binding vs persuasive" is simplistic                     | Rules-based on court hierarchy and jurisdiction; document its limits          |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                           |
| ----- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| MVP   | A live laptop demo shows hybrid + re-rank beating BM25 on a 20-query scoreboard, with binding-authority ranking, verified citations and guardrails. |
| Full  | All 5 experiments are reported on 220k cases with 50+ labeled queries, an ablation study and a failure analysis.                                    |

## 4.10 MVP multi-agent implementation and Ollama

The MVP is agentic even though the core search and SQL engines remain deterministic. It must demonstrate real role separation, typed handoffs and bounded tool use.

### MVP framework architecture

| Layer                             | Framework or runtime   | MVP requirement                                                                                                                                                                                               |
| --------------------------------- | ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Primary graph orchestrator        | **LangGraph**          | Implement query routing, agent handoff, checkpointing, retries and human-review branches as the main runtime.                                                                                                 |
| Local model runtime               | **Ollama**             | Run one small 3B–8B instruct model through an OpenAI-compatible or native HTTP adapter for parsing and synthesis. The core result must not depend on it.                                                      |
| Google specialist adapter         | **Google ADK**         | Optional for a production-style specialist service or Google-hosted model. Use it only behind a framework-neutral agent interface and verify its MCP/A2A/Ollama provider support in the selected SDK version. |
| AWS specialist adapter            | **AWS Strands Agents** | Optional for AWS-hosted production specialist agents using Bedrock or an Ollama/OpenAI-compatible endpoint behind an adapter. It is not required by the laptop MVP.                                           |
| Tool plane                        | **MCP**                | PostgreSQL, Qdrant, BM25, graph, source and citation tools are exposed through MCP with JSON schemas.                                                                                                         |
| Cross-service agent collaboration | **A2A**                | Optional for independently deployed specialist services only. MVP specialist agents communicate through LangGraph state unless A2A is explicitly enabled.                                                     |

**Recommended MVP combination:** LangGraph orchestrates 3–5 typed specialist roles; Ollama supplies local language capability; PostgreSQL/Qdrant/BM25 remain MCP tools; Google ADK and AWS Strands are adapter-tested but not required for the demo. This gives an agentic MVP while preserving a deterministic fallback.

### Required MVP agent topology

Use these specialist roles for Open Casebook:

1. **PLAN_AGENT:** query decomposition, jurisdiction/temporal parsing, authority ranking, citation verification and update review
2. **RETRIEVAL_AGENT:** invokes BM25, dense and structured retrieval tools through MCP.
3. **EVIDENCE_AGENT:** validates citations, numbers, source versions and unsupported claims.
4. **SAFETY_AGENT:** applies domain guardrails and decides whether to answer, abstain or request human review.
5. **UPDATE_AGENT:** optional for source or index refresh and index-promotion review.

Only the RETRIEVAL_AGENT and UPDATE_AGENT may call external corpus tools. Only the EVIDENCE_AGENT may validate citations. Only the SAFETY_AGENT may mark a response as refused or human-review-required.

### Ollama integration requirements

- Use Ollama through a provider interface so the MVP can switch among Ollama, a hosted model and a template-only mode.
- The default model is a 3B–8B quantized instruct model appropriate for the M5; the exact model, licence and context length are recorded as a verified configuration.
- Set temperature to 0–0.2 for parsing and 0.2–0.5 for synthesis, with JSON output and Pydantic schema validation.
- Every model call receives source snapshot, index version, retrieved evidence IDs and a timeout budget.
- Cache validated plans and summaries in Redis/PostgreSQL for repeated runs. Cache keys include prompt template version, model, snapshot and index version.
- If Ollama is slow, unavailable or malformed, degrade to rule/templates and continue without a paid API.
- Never send invention, patient, journalist, permit or proprietary text to an external model unless the UI explicitly approves it.

### Hosted provider support (OpenRouter)

- OpenRouter is supported as an optional hosted provider behind the same provider interface, in priority order OpenRouter -> Ollama -> template-only.
- It is configured only through environment variables (`OPEN_CASEBOOK_OPENROUTER_API_KEY`, `_MODEL`, `_BASE_URL`); keys must never be committed and `.env.example` documents the variables.
- The provider must send `Authorization`, `HTTP-Referer` and `X-Title` headers and prefer a JSON response format for planning calls.
- Any non-200 status, timeout or malformed JSON must degrade to the next provider, never raise.
- Model-generated prose is displayed only when it cites at least one retrieved case; otherwise the grounded template answer is used.
- The API trace records which provider served the request so provider quality can be compared during evaluation.

### Google ADK and AWS Strands integration requirements

- Implement `AgentProvider` and `AgentRuntime` adapters in Python. LangGraph owns state and routing; provider adapters execute one specialist task.
- Google ADK is an optional specialist runtime for vision, translation or hosted model review where Google services provide demonstrable benefit.
- AWS Strands is an optional production runtime for Bedrock-backed or AWS-managed specialists. Use a provider-neutral task schema so the same LangGraph state can run on Ollama, ADK or Strands.
- ADK and Strands adapters must support the same MCP tool policy, A2A lifecycle and audit envelope.
- Do not run ADK or Strands in-process solely as aliases for LangGraph nodes. Enable an external runtime only when it adds isolation, a real provider capability or an independent deployment boundary.
- The MVP must include a LangGraph + Ollama run that passes the project acceptance test without ADK or Strands.

### Agent output contracts

- `Plan`: route, entities, filters, subqueries, confidence and clarification need.
- `Retrieval`: evidence IDs, source versions, ranked results and stage traces.
- `Evidence`: claim/citation pairs, verified facts, unsupported claims and confidence.
- `Safety`: answer/refuse/review status, reason codes and applicable policy.
- `FinalAnswer`: response, evidence, caveats, model mode and execution trace.

### MVP Mermaid: agentic request flow

```mermaid
flowchart LR
    Request[React request] --> API[FastAPI]
    API --> Lang[LangGraph orchestrator]
    Lang --> Plan[PLAN_AGENT with Ollama or rules]
    Plan --> Route{Typed route}
    Route --> MCP[MCP tool router]
    MCP --> BM25[BM25]
    MCP --> Qdrant[Qdrant]
    MCP --> PG[PostgreSQL]
    MCP --> Graph[Graph tools]
    BM25 --> Evidence[Retrieval evidence]
    Qdrant --> Evidence
    PG --> Evidence
    Graph --> Evidence
    Evidence --> Verifier[EVIDENCE_AGENT]
    Verifier --> Safety[SAFETY_AGENT]
    Safety -->|High risk| Human[Human review]
    Safety -->|Approved| Response[Grounded answer]
    Human --> Response
    Response --> Trace[PostgreSQL checkpoint and trace]

    Lang -.optional specialist.-> ADK[Google ADK adapter]
    Lang -.optional production.-> Strands[AWS Strands adapter]
    ADK -.A2A only if deployed.-> Lang
    Strands -.A2A only if deployed.-> Lang
```

### MCP and A2A within the MVP

- LangGraph specialist nodes call MCP tool servers in-process or over local authenticated transport.
- A2A is disabled for normal MVP execution. Enable it only for a genuinely independent specialist service or externally reviewed role.
- An A2A-enabled specialist publishes an Agent Card, accepts LangGraph task payloads and returns typed artifacts plus evidence IDs.
- MCP capabilities, SQL permissions and source access are not delegated to an agent by prompt. They remain enforced in the tool server and policy layer.

### Agentic evaluation and acceptance

- Add pytest cases for plan schema, provider fallback, Ollama failure, tool failure, state resume, evidence verification and safety escalation.
- Add Jest cases for agent mode, progress, checkpoint/human review, A2A disabled/enabled and provider fallback states.
- Report route accuracy, tool-call success, evidence grounding, agent step latency, Ollama fallback rate and total p50/p95/p99 latency.
- Compare no-agent, LangGraph + rules, LangGraph + Ollama and optional ADK/Strands adapters on the project test set.
- The MVP fails review if agent composition is not repeatable or if an LLM can produce a result without verifiable evidence.

## Queue-based production decision: Open Casebook

### Queue assessment

**Recommended production choice:** RabbitMQ primary; Kafka optional for replay and corpus-event fan-out

| Workload characteristic | Why it matters                                               | Required queue behavior                                                                                |
| ----------------------- | ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------ |
| Arrival pattern         | Sources, users and background jobs arrive at different rates | Preserve ordering only where the project requires it; otherwise allow parallel workers                 |
| Payload                 | Documents, embeddings or structured events differ in size    | Store large artifacts in object storage and pass snapshot/record IDs in messages                       |
| Replay                  | Some reprocessing needs to replay a source window            | Use an immutable topic or broker retention when replay is required; otherwise use a durable task queue |
| Delivery                | Correctness may require exactly-once effects                 | Use at-least-once delivery plus idempotency keys and outbox/inbox state                                |
| Consumption             | Multiple independent consumers may need the same event       | Use Kafka consumer groups or RabbitMQ exchanges according to the selected topology                     |

### Queue selection by project workload

```mermaid
flowchart TD
    Work[Open Casebook workload] --> Q1{Continuous high-volume event stream?}
    Q1 -->|Yes| Kafka[Kafka: partitioned replayable stream]
    Q1 -->|No| Q2{Task fan-out and acknowledgement priority?}
    Q2 -->|Yes| Rabbit[RabbitMQ: durable task exchange]
    Q2 -->|No| Q3{Low-volume scheduled source jobs?}
    Q3 -->|Yes| Task[RabbitMQ or managed work queue]
    Q3 -->|No| Scheduled[Scheduler plus worker without broker]

    Kafka --> Replay[Replay and audit]
    Rabbit --> Ack[Retry and dead-letter]
    Task --> Ack
```

### Functional queue requirements

- The MVP queue behavior may use an in-process or Redis-backed task adapter, but it must implement the same job states and idempotency contract as production.
- Every ingestion, embedding, graph, evaluation and index-promotion job gets a source snapshot, job ID, idempotency key and retry policy.
- Large files, vectors and generated reports are stored in object storage; queue messages carry references, not document bodies.
- Poison messages go to a dead-letter queue with the source, error and replay instructions.
- Worker restarts resume without duplicating PostgreSQL rows, Qdrant points or source snapshot records.
- Queue depth and oldest message age are SLO inputs for autoscaling and source freshness alerts.

**Acceptance gate:** demonstrate at-least one delivery, retry, poison-message, restart and replay scenario for the selected broker. Load-test the broker against 2x forecast throughput and the project’s source snapshot size.
