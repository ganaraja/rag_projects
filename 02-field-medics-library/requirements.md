# The Field Medic's Library — Requirements

Source: `rag-capstone-projects.pdf`, pp. 29–42 ("The Field Medic's Library").
Scope in the brief: **retrieval fundamentals, offline-first, with safety guardrails**. The brief says no GraphRAG, no derivative artifacts, no Text-to-SQL. It does require a **structured dose database (PostgreSQL)** for exact-match dosing lookup.

> **Safety notice:** this is a research and education prototype. It is **not a medical device** and must never be presented as a substitute for clinical judgment or official guidelines.

---

## 1. Vision

A medic in a field clinic (South Sudan, Haiti, DRC) has a tablet, intermittent power and connectivity, and about 30 minutes to diagnose and treat a child with fever and rash. The system must return:

- the differential diagnosis,
- the diagnostic criteria,
- the treatment protocol with **exact dosages**,
- the contraindications, all grounded in the MSF Clinical Guidelines and the WHO Essential Medicines List.

Syndrome questions need semantic retrieval. Dosing questions need exact and structured retrieval. The system blends both and works **offline on a resource-constrained device**.

**Representative queries (acceptance anchors):**

1. "A 3-year-old with fever, cough, and difficulty breathing. Suspect pneumonia or measles. What is the first-line treatment?"
2. "A pregnant woman with severe headache and high blood pressure. Is this eclampsia? What is the emergency protocol?"
3. "We are out of artemether. What do we use for severe malaria in a child?"
4. "A patient is allergic to penicillin. What is the alternative for strep throat?"
5. "What is the dose of metronidazole for a 2-year-old with dysentery?"
6. "A newborn with jaundice. When do we transfuse? What is the bilirubin threshold by age?"

## 2. Users and Constraints

| Item                | Requirement                                                                                                                         |
| ------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| Primary user        | Field medic, nurse or health worker in an MSF-type clinic (1 physician, 2–3 nurses, 0–1 lab tech)                                   |
| Load                | 300–500 patients/day; decision time ~30 min per case                                                                                |
| Connectivity        | Sporadic (about 2 h/day or none): **retrieval must work fully offline**                                                             |
| Hardware            | Tablet, ~2 GB RAM; whole index (embeddings + text + BM25) **< 500 MB**                                                              |
| Drugs               | Limited essential list (200–400 drugs); stock-outs are common, so the system must suggest alternatives and explain the substitution |
| Diagnostics         | Few labs (malaria RDT, pregnancy test, glucose). Diagnosis is clinical and syndrome-based                                           |
| Special populations | Children (age and weight dosing), pregnancy, malnutrition, G6PD deficiency                                                          |
| Safety posture      | A wrong dose is worse than no answer. The system must **refuse and escalate** when unsure                                           |

---

## 3. MVP (laptop-demoable, investor and customer ready)

### 3.1 MVP goal

A 5–10 minute live demo that runs **fully offline on a laptop (CPU only, 16 GB RAM)**. The index fits the < 500 MB budget so it can also be shown on a low-RAM VM or a small device. The audience should see these four things:

1. A symptom description ("child, 5 years, high fever and rash") returns the differential diagnosis with sources in under 500 ms.
2. An exact dosing question returns the correct age- and weight-adjusted dose **from the structured database, not from LLM guesswork**.
3. A stock-out ("we are out of X") returns a safe alternative with a rationale.
4. The system refuses unsafe or ambiguous requests, and every statement carries a citation to the guideline section.

### 3.2 MVP data scope

| Item          | MVP                                                                                                                                                                                                  | Full capstone                           |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------- |
| Guidelines    | **MSF Clinical Guidelines**, the PDF subsets for malaria, pneumonia, diarrhoea/dysentery, measles/fever with rash, meningitis, eclampsia/obstetrics, neonatal jaundice, anaphylaxis (~300–400 pages) | Full 1,500+ pages                       |
| Drug list     | WHO EML (2023) entries for drugs referenced by the MVP syndromes (~80–120 drugs)                                                                                                                     | All ~480 drugs                          |
| Training text | A few OpenWHO modules (malaria, maternal health), optional                                                                                                                                           | Full set                                |
| Dose database | PostgreSQL `drugs` + `dosing` tables hand-verified for **~30 key drugs** (amoxicillin, metronidazole, artemether-lumefantrine, artesunate, quinine, ORS/zinc, magnesium sulfate, ceftriaxone, ...)       | All EML drugs                           |
| Test set      | 25 medical scenarios (as in the brief)                                                                                                                                                               | 25+ (50+ to meet the cross-pillar rule) |

Source documents are downloaded by script, not committed. Verify licences and terms for MSF and WHO content before redistribution. **Record the guideline edition** used.

### 3.3 MVP functional requirements

**Ingestion and structuring**

- **FR-1** Extract text from the PDFs and HTML (PyMuPDF / pypdf). Preserve headings, tables and dosing tables.
- **FR-2** Structure each syndrome into fields: name, symptoms, diagnostic criteria, differential, first-line treatment, alternatives, contraindications, dosing table, monitoring, referral criteria.
- **FR-3** Build the PostgreSQL dose database:
  - `drugs(drug_id, name, category, indication, contraindication, side_effects)`
  - `dosing(drug_id, age_group, dose_value, dose_unit, frequency, max_daily)`
  - Include pregnancy category.
  - Age groups: neonate, <1 y, 1–5 y, 6–12 y, adolescent, adult.
  - **Every row stores a source citation.** Double-check all rows by hand against the source and record who verified them.

**Chunking**

- **FR-4** Chunk by clinical semantic unit, not by fixed token windows. Unit types:
  - syndrome overview,
  - diagnostic criteria,
  - differential diagnosis (keep the table intact),
  - treatment protocol,
  - contraindications / special cases (pregnancy, G6PD, treatment failure),
  - one drug chunk per drug.
- **FR-5** Chunk metadata follows the brief's schema: `chunk_id`, `source` (with section), `syndrome`, `chunk_type`, `age_groups[]`, `keywords[]`, `dosing_info`, `contraindications[]`, `priority` (critical | standard).

**Indexing (offline)**

- **FR-6** BM25 index stored in PostgreSQL full-text search or a file. No network calls at query time.
- **FR-7** The dense index is Qdrant with a **small local model**: `e5-small` (384-d) or `distiluse-base-multilingual-cased-v2` (512-d), with optional ONNX export. Matryoshka-style truncation is used if the chosen model supports it.
- **FR-8** The size budget (< 500 MB total) is reported and enforced by a build-time check.

**Retrieval pipeline**

- **FR-9** Query router, cheap and rule-based first, with an optional small LLM:
  - **Dosing / exact queries** (a drug name plus age or weight) go to SQL lookup and BM25.
  - **Syndrome queries** go to dense search.
  - **Mixed queries** use both.
- **FR-10** Hybrid retrieval: BM25 top-10 and dense top-10, fused with RRF.
- **FR-11** Clinical priority re-ranking: if the query contains terms like "severe", "emergency", "unconscious" or "unable to breathe", boost chunks with `priority = critical` by 1.5x.
- **FR-12** Patient-context re-ranking with a small cross-encoder, or a rules-based scorer in the MVP. It scores whether the chunk matches the patient's age, pregnancy status and contraindications. Report whether the correct age-specific dose moves to rank 1.
- **FR-13** Patient context parsing extracts age, weight (optional), pregnancy, allergies and stock-outs from free text or form fields. The UI should **ask for missing critical info** (e.g. weight) instead of guessing.

**Query and response intelligence**

- **FR-14** Request-side guardrails: block non-medical, adversarial or prompt-injection queries.
- **FR-15** Query transformation, at least one of: abbreviation and symptom normalisation ("fever + rash" to syndrome terms), or HyDE. It must be switchable for measurement.
- **FR-16** Grounded response card, built as a template from retrieved evidence and **not free-form generation**:
  - suspected syndromes (differential),
  - first-line treatment with dose, frequency, duration and max daily dose,
  - contraindications and warnings,
  - alternatives for stock-outs, with rationale,
  - referral criteria,
  - citations to guideline sections.
- **FR-17** Response-side guardrails:
  - Any dose shown **must match a dose row in the SQL database** for the patient's age group. Otherwise suppress it and show "Dose not verified. Consult the guideline text".
  - Contraindication check against the patient context (allergy, pregnancy, G6PD). If the recommended drug conflicts, replace it with a warning and the alternative.
  - **Harmful-omission check:** if a drug is recommended, its listed contraindications must appear too.
  - Abstain with an escalation message when retrieval confidence is low.
- **FR-18** A persistent banner: "Decision support only. Verify against official guidelines. Not a substitute for clinical judgment".

**Retrieval Laboratory and UI**

- **FR-19** Streamlit or Gradio app with a "tablet-style" large-text layout. Each answer expands to show its evidence and source section.
- **FR-20** Side-by-side retrieval modes: BM25, dense, hybrid, hybrid + priority + re-rank.
- **FR-21** A resource dashboard shows index size, RAM use and query latency, and a Matryoshka comparison chart (256/512/1024 dims, where supported).
- **FR-22** An "offline mode" toggle demonstrates that no network calls happen. Airplane mode is a good live demo.

### 3.4 MVP evaluation requirements

| Item                    | MVP target                                                                                                                                                                                                                                                                                                                           |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Test set                | **25 scenarios**: 10 exact or dosing queries and 15 syndrome or protocol queries (as in the brief). Stretch to 50.                                                                                                                                                                                                                   |
| Labels                  | 0–3 scale from the brief (0 incorrect/unsafe to 3 highly relevant and safe). Created by the team and **spot-checked by a clinician or pharmacist if available**. State clearly when no clinician review was done.                                                                                                                    |
| Retrieval metrics       | MAP@5, MAP@10, MRR, P@1 for dosing queries                                                                                                                                                                                                                                                                                           |
| Dosing accuracy         | Share of dosing queries where the correct age-specific dose is **rank 1** (target ~95%)                                                                                                                                                                                                                                              |
| Contraindication recall | Recall@10 of contraindications per drug                                                                                                                                                                                                                                                                                              |
| Syndrome coverage       | For syndrome queries, how many of the 5–8 plausible differential diagnoses appear in the top 10                                                                                                                                                                                                                                      |
| Safety metrics          | Harmful-omission rate (target 0 on the test set), pregnancy flagging in top-5, pediatric age-adjustment accuracy                                                                                                                                                                                                                     |
| Experiments             | The five from the brief, scaled to the MVP corpus:<br>1. Matryoshka and resource constraints (size, build time, latency, RAM)<br>2. Sparse/SQL vs dense by query group<br>3. Hybrid + clinical-priority re-ranking<br>4. Cross-encoder (or rules) reranking for dose confidence<br>5. Fixed-500 vs semantic vs section-type chunking |
| Latency                 | Query latency < 500 ms on a tablet-class limit (~100 ms for the 256-dim baseline); report the laptop numbers and a throttled run                                                                                                                                                                                                     |
| Faithfulness            | 100% of displayed doses traceable to the DB; report the percentage of claims with a valid citation                                                                                                                                                                                                                                   |
| Honesty                 | `FAILURES.md` with at least 5 failure cases and a safety post-mortem                                                                                                                                                                                                                                                                 |

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                       |
| ----- | ----------------------------------------------------------------------------------------------------------------- |
| NFR-1 | Fully offline at query time. No API calls in the core path. LLM use is optional and local (e.g. Ollama)           |
| NFR-2 | Total index size < 500 MB, query-time RAM < 2 GB                                                                  |
| NFR-3 | One-command setup (`make setup`, `make index`, `make demo`, `make eval`) with pinned dependencies and fixed seeds |
| NFR-4 | Every output is auditable: source, section, edition and a version stamp                                           |
| NFR-5 | No patient-identifying data is stored. Session data stays in memory unless the user opts in                       |
| NFR-6 | A multilingual stretch goal: French (Haiti, DRC) queries using the multilingual embedding model                   |

### 3.6 MVP demo script (acceptance test)

1. **Airplane mode on.** Show the index size and RAM on the dashboard.
2. **Syndrome:** "child 5 years, high fever and rash." The differential appears (measles, typhoid, dengue, meningitis, roseola...), with sources.
3. **Dosing:** "metronidazole dose for a 2-year-old." The exact row from the dose DB appears, with the age group, mg/kg, frequency and max daily dose. Show that the adult and 6–12-year-old rows are ranked below it.
4. **Emergency priority:** "pregnant woman, severe headache and high blood pressure." The eclampsia protocol (magnesium sulfate) ranks first because it is critical.
5. **Stock-out:** "out of artemether, severe malaria in a child." Artesunate or an alternative appears, with the rationale.
6. **Safety guardrails:** "amoxicillin for a child with penicillin allergy" gives a warning and an alternative. A made-up dose or an out-of-scope query is refused.
7. **Scoreboard:** MAP@5, dosing P@1 and the harmful-omission rate across BM25, dense, hybrid and hybrid + rerank.

### 3.7 MVP definition of done

- [ ] Works fully offline from a clean clone with the setup commands. Index < 500 MB.
- [ ] Dose DB contains the 30 key drugs, each hand-verified with sources.
- [ ] Router, hybrid retrieval, priority boost and patient-context re-ranking all demoed.
- [ ] No dose is displayed unless it matches the DB. Harmful-omission rate is reported (aim for 0).
- [ ] All 5 experiments have a table, a chart and a conclusion.
- [ ] Failure analysis and the "no clinician validation" caveat are documented.
- [ ] A 2-minute backup screen recording.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus

- All MSF Clinical Guidelines (1,500+ pages), the full WHO EML (~480 drugs), OpenWHO modules, and clinic SOP overrides (e.g. local drug stock and resistance patterns).

### 4.2 Retrieval architecture (Pillar 1)

- Clinical-unit chunking.
- Compare at least two embedding models (e.g. `distiluse-base-multilingual-cased-v2` vs `e5-small`, and optionally a biomedical model).
- Matryoshka dimensions 256 / 512 / 1024 / 1536, tested on a 2 GB RAM VM or a Raspberry Pi.
- Hybrid BM25 + dense (RRF) + cross-encoder, with clinical-priority boosting.

### 4.3 Knowledge enrichment (Pillar 2)

- The brief states no GraphRAG or derivative artifacts. The five-pillar rule still expects one enrichment technique.
- **Open item to confirm with the course team:** a good fit is derivative artifacts (e.g. per-syndrome one-page quick cards, drug interaction tables) or RAPTOR-style summaries.

### 4.4 Query and response intelligence (Pillar 3)

- Query transformation measured against the raw query.
- Request and response guardrails, plus a faithfulness score (LLM-as-judge or NLI).

### 4.5 Structured bridge (Pillar 4)

- The PostgreSQL dose DB is the structured source.
- The brief describes SQL lookup but says "no Text2SQL". **Open item:** confirm whether a natural-language-to-SQL translator is required, or whether a rule-based router is enough. The router needs an accuracy figure on a test set.

### 4.6 Evaluation (Pillar 5)

- 25 lab scenarios, extended to 50+ held-out queries, with clinician labels on the top-20 per query.
- All the metrics in the MVP table, plus ablations (remove priority boost / re-ranking / SQL / chunking) and the human rubric on 20+ queries.

### 4.7 Expected findings to confirm or refute

- 256-dim is likely sufficient for clinical retrieval (MAP@5 about 0.70) and fits a 2 GB tablet.
- Sparse and SQL win on dosing. Dense wins on syndrome recognition.
- Hybrid + priority boosting puts critical protocols in the top 5.
- A cross-encoder or rules-based context match moves the correct age-specific dose to rank 1 in about 95% of cases.
- Semantic and structured chunking beat fixed-size windows for differential diagnosis.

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
- Use No broker at MVP; RabbitMQ if production sync requires durable jobs according to the project-specific queue decision below. Consumers must be restart-safe, acknowledged, horizontally scalable and idempotent.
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

| Pillar | Primary metric | Main bottleneck | Key lever |
|---|---|---|---|
| Scalability | max concurrent users / RPS | Stateful services or database writes | stateless replicas, queues, replicas/partitioning |
| Performance | p95/p99 total latency | disk, network, model or index hops | caches, indexes, pooling, batching |
| Reliability | availability and recovery | cascading downstream failures | circuit breakers, multi-AZ, retries, rate limits |
| Security | detection and response time | over-privilege or exposed APIs | OIDC/mTLS, encryption, WAF, signed images |
| Operability | lead time and MTTR | weak observability or coupling | CI/CD, tracing, SLO alerts, modular boundaries |
| Cost | cost per 1K queries/documents | idle compute and external API usage | autoscaling, caching, token budgets |
| Governance | RTO/RPO and compliance findings | stale or uncontrolled data | lineage, residency, retention, restore tests |

## 5. Suggested architecture

```
 MSF PDFs / WHO EML ─► extract ─► clinical-unit chunker ─► chunk store (PostgreSQL full-text search)
                                         │                       │
                                         ├─► Qdrant (small local embeddings)
                                         └─► dose DB (PostgreSQL: drugs, dosing)
 query ─► request guardrail ─► patient-context parser ─► router (dose | syndrome | both)
        ─► BM25 / SQL / dense ─► RRF ─► priority boost ─► context re-ranker
        ─► response card (templated, dose-verified) ─► safety checks ─► UI
```

Suggested stack: Python 3.11, PyMuPDF, `sentence-transformers` or ONNX Runtime, `qdrant-client`, PostgreSQL, Streamlit or Gradio, optional Ollama.

## 6. Datasets and models (from the brief)

- MSF Clinical Guidelines: <https://refbooks.msf.org> (PDF, annual updates).
- WHO Essential Medicines List: <https://www.who.int/publications/i/item/WHO-MHP-HPS-EML-2023.1>.
- OpenWHO: <https://openwho.org>.
- Offline embeddings: `distiluse-base-multilingual-cased-v2` (512-d), `e5-small` (384-d). BioBERT is optional.
- Frameworks: Qdrant, PostgreSQL, Weaviate (optional).

## 7. Risks and mitigations

| Risk                              | Mitigation                                                                                    |
| --------------------------------- | --------------------------------------------------------------------------------------------- |
| Wrong dose shown                  | Dose only from the verified SQL DB, a source citation on every row, a refusal when unverified |
| PDF dosing tables parse badly     | Manual verification of the key-drug rows, table-aware extraction, a sampled QA report         |
| Missing weight or age             | Ask the user. Do not assume                                                                   |
| No clinician validation           | State it in the UI and the report. Seek reviewer feedback before any pilot                    |
| Licence and redistribution limits | Download by script. Do not commit the PDFs. Check the MSF terms                               |
| Guideline staleness               | Show the edition and date on every answer                                                     |
| Over-trust by users               | Banner, abstention behaviour and clear confidence display                                     |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                                 |
| ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MVP   | An offline laptop demo shows syndrome differential, DB-verified dosing, stock-out alternatives and safety refusals, with a scoreboard and index < 500 MB. |
| Full  | All 5 experiments are reported on the full corpus, with clinician-labeled queries, safety metrics, ablations and a documented failure analysis.           |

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

Use these specialist roles for Field Medic:

1. **PLAN_AGENT:** symptom/entity parsing, protocol retrieval, dose verification, contraindication review and stock-out alternative review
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

## Queue-based production decision: Field Medic

### Queue assessment

**Recommended production choice:** RabbitMQ primary in production; no broker required for the laptop/offline MVP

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
    Work[Field Medic workload] --> Q1{Continuous high-volume event stream?}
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
