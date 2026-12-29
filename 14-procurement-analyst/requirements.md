# The Procurement Analyst — Requirements

Source: `rag-capstone-projects.pdf`, PDF pp. 165–177 (printed pp. 164–175), "The Procurement Analyst". Cross-cutting rules from the "Five Pillars" section (PDF pp. 6–12).
Scope in the brief: **structured-data-dominant RAG**. The database (FPDS-style contract records) is the primary asset and unstructured text (RFPs, performance narratives) is secondary. The brief **includes**:

- **Text-to-SQL** as the "dominant technical challenge" (Pillar 4),
- **RAPTOR-style market summaries** over clusters of contracts,
- **derivative artifacts** (competitive analysis matrix, risk assessment, regulatory checklist) described as "essential",
- **hybrid retrieval** (SQL filters + dense + BM25) with a re-ranking cascade.

**GraphRAG** is marked as required-but-secondary in the brief's affinity table, but the project chapter gives no graph design. See open item in 4.3.

> **Data notice:** public federal procurement data is used for research and education. Performance narratives in the MVP may be **synthetic** (see 3.2) and must be labelled as such. Outputs are decision support for market research, not legal or contracting advice.

---

## 1. Vision

A US federal procurement officer (or a vendor's capture manager) is about to draft an RFP. Today they either learn SQL against raw FPDS tables or rely on intuition. The brief frames it this way: "information asymmetry is cost". The system must, in seconds:

- parse a narrative request into structured constraints (value range, NAICS, region, contract vehicle, date range),
- run validated SQL over the contract database,
- semantically match the RFP's scope to historical contract descriptions,
- re-rank by vendor performance and contract outcome,
- synthesise a **competitive analysis** (matrix, market summary, risk notes, regulatory checklist) with source attribution.

The brief's business target: cut the competitive-landscape research for an RFP from a **20-hour manual baseline to about 5 hours** (a 3–4x speed-up).

**Representative queries (acceptance anchors):**

1. "For a $5M software development contract in the Northeast, what did we pay last fiscal year, what were the typical contract vehicles, and which vendors won?"
2. "For a 3-year IT infrastructure management contract in the Northeast with estimated value $3–5 million, show me all similar contracts awarded in the past 2 fiscal years. Who were the vendors? What was the contract vehicle (GSA schedule, competitive sealed bid, sole-source)? What was the average price per year? What performance issues came up?"
3. "Show me all SAIC contracts over $10M from the Department of Defense in the past 3 years."
4. "What are the highest-value IT contracts awarded to 8(a) certified vendors in my region in the past 2 years?"
5. "Show me similar contracts for a $5M IT infrastructure project in the Northeast." (the brief's success-criteria query)
6. "I need an IT contractor for our research center in Boston." (implicit value, NAICS and region)

## 2. Users and Constraints

| Item              | Requirement                                                                                                                                                |
| ----------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Primary user      | Procurement officer at a civilian agency (GSA, NIH, NSF, NASA) or DoD; secondary: vendor capture or bid manager                                            |
| Workflow          | Pre-RFP market research. RFPs are 50–200 pages (brief), proposals 100–500 pages, 5–20 responses per RFP                                                    |
| Stakes            | Multi-million-dollar decisions. A missed contract history or a misread requirement is costly                                                               |
| Data shape        | FPDS records: semi-structured, 100+ fields. RFPs: PDFs, narrative. Vendor profiles: SAM.gov registration data, certifications (8(a), WOSB, VOSB)           |
| Temporal validity | A 2020 contract under different rules may not apply to a 2026 RFP. Results must carry dates and flag age                                                   |
| Jargon            | NAICS, CAGE, DUNS (see open item on UEI), FFP vs T&M, GSA schedule, IDIQ, 8(a), CMMC. Natural language must map to these with high precision               |
| Data lag          | FPDS has a 1–2 month update lag and incomplete performance data (brief)                                                                                    |
| Safety posture    | Never invent a contract, a dollar figure or a vendor. Every number comes from a SQL result or a cited chunk. Reject implausible queries rather than answer |

---

## 3. MVP (laptop-demoable, investor and customer ready)

### 3.1 MVP goal

A 5–10 minute live demo on a **single laptop (CPU only, 16 GB RAM, no GPU)** with no paid service. An optional local LLM (Ollama) or cheap API improves quality, but every step has a deterministic fallback. The audience should see five things:

1. **Plain English to a validated SQL query** over real federal contracts, with the SQL shown, executed and checked (no hallucinated rows).
2. **"Paste an RFP"** and get the extracted structured profile (scope, value, duration, location, evaluation weights, key dates, special requirements), then a ranked list of the most similar past contracts.
3. A **competitive analysis pack** generated in seconds: comparison matrix, market summary, per-contract risk notes and a regulatory checklist, every figure cited.
4. A **live scoreboard**: SQL-only vs semantic-only vs hybrid + cascade, and Text-to-SQL accuracy, with and without the validator and few-shot examples.
5. A **business value counter**: minutes to produce the market brief vs the brief's 20-hour manual baseline. Implausible requests (e.g. a $50B single contract) are flagged, not answered.

### 3.2 MVP data scope

| Item                   | MVP                                                                                                                                                                                                                                 | Full capstone                                      |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- |
| Contract records       | **~50,000 awards** for one agency and fiscal year (the brief's starter: one FY, one large agency, 50K–200K records), loaded into PostgreSQL or DuckDB. Keep ~25–40 key fields, not all 100+                                             | 2M+ records, past 5–10 years, 100+ fields          |
| Vendors                | The ~5,000–8,000 vendors appearing in the subset. Name, location, certifications, past-performance score                                                                                                                            | All SAM.gov vendors tied to the contracts          |
| Reference tables       | `agencies`, `naics_codes` (full Census list is small), `contract_vehicles` (GSA schedules, IDIQ, BPA)                                                                                                                               | Same, full                                         |
| RFPs                   | **15 public RFPs** from SAM.gov Opportunities (IT services focus), ~1,500–3,000 section chunks                                                                                                                                      | 50–100 RFPs (brief)                                |
| Contract descriptions  | The free-text description field of the 50K records (embedded). A **10K-contract semantic subset** keeps embedding time on CPU under ~10 min                                                                                         | All records                                        |
| Performance narratives | **~2,000 reviews**, mostly **synthetic**, generated from structured outcomes and labelled `synthetic=true` in the UI. **Verify**: real CPARS data is not public, so the brief's "past-performance reviews" cannot be sourced openly | Real or partner-provided narratives, if obtainable |
| Gold NL-to-SQL set     | **30** hand-written questions with gold SQL and results                                                                                                                                                                             | 50+ (brief: 50; fine-tuning set 100–200)           |
| Retrieval test set     | **15 RFPs x labelled relevant contracts** (graded 0–3), plus 25 mixed queries. Total **40+ queries**; stretch to 50                                                                                                                 | 50–100 RFPs with expert labels                     |

Notes and substitutions to verify:

- **Download by script, do not commit data.** Pin the fiscal year, agency, extraction date and file hashes.
- The brief points to FPDS (`api.fpds.gov`, `sam.gov/data-services`). FPDS access has been moving to SAM.gov, and **USAspending.gov bulk downloads** carry the same award fields. Treat USAspending as the likely practical MVP source (**verify current availability and field names**).
- The brief uses DUNS. **Verify** whether current data uses the UEI instead, and map accordingly.
- The brief's SQL uses MySQL (`DATE_SUB(CURDATE(), ...)`). The MVP uses PostgreSQL or DuckDB, so SQL must use an **as-of date parameter** (fixed for reproducibility), not `CURDATE()`.
- Regional grouping (`agency_region`, "Northeast") is not an FPDS field. Derive it from place-of-performance state via a documented mapping table.

### 3.3 MVP functional requirements

**Ingestion and structuring**

- **FR-1** Load award data into a relational store with the brief's core tables: `contracts`, `contract_line_items` (if available), `vendors`, `agencies`, `naics_codes`, `contract_vehicles`. Add a documented column dictionary (name, meaning, type, example), since the brief notes "unclear field meanings".
- **FR-2** Clean and normalise: dates, currency, vendor name variants, NAICS codes, contract vehicle labels. Report rows dropped and why.
- **FR-3** RFP parsing: extract text from PDFs, detect standard sections (Statement of Work, Evaluation Criteria, Contract Terms), then extract a structured **RFP profile**: scope (service, estimated value, duration, location, certifications), evaluation criteria weights, special requirements (clearance, CMMC level, union labour, 8(a)), and key dates.
- **FR-4** Extraction pipeline per the brief: (a) regex/NER for organisations, contract types (FFP, T&M) and numeric fields, (b) section-based extractors, (c) **optional** LLM refinement to turn requirements into typed records (e.g. `{type: SLA, metric: incident-resolution, level: 24/7, target: 4-hour}`). Without an LLM, (a) and (b) alone must run.

**Chunking**

- **FR-5** Structural chunking. RFPs are chunked **by section**, not by token window. Each contract record is **one chunk** with its metadata (brief). Performance narratives are chunked per review.
- **FR-6** Chunk metadata: `chunk_id`, `source_type` (rfp | contract | review), `source_id`, `section`, `naics_code`, `agency`, `fiscal_year`, `contract_value`, `vendor_id`, `synthetic` (bool).

**Indexing**

- **FR-7** BM25 index (PostgreSQL full-text search or `rank_bm25`) over contract ID, vendor name, agency name and description text (the brief's lexical targets).
- **FR-8** Dense index (Qdrant) over contract descriptions and RFP scope statements, using a small local model (`bge-small-en-v1.5` or `e5-small`, 384-d). Compare at least two models (Pillar 1). Domain fine-tuning is optional in the MVP.
- **FR-9** Build-time report: row counts, index sizes, build time and peak RAM.

**Retrieval pipeline**

- **FR-10** Query router: classify each request as **structured** (SQL only, e.g. "SAIC contracts over $10M at DoD"), **semantic** (scope matching), or **hybrid** (the brief's flagship query). Rule-based first, optional small LLM.
- **FR-11** Text-to-SQL: few-shot prompting with hand-crafted examples (brief), schema-aware prompt, and a **deterministic slot-filling fallback** (value range, NAICS, region, vehicle, dates, vendor, certification) that emits parameterised SQL from templates when no LLM is available. Read-only database connection, allow-listed tables, `SELECT` only, `LIMIT` enforced.
- **FR-12** SQL validator (semantic validation per the brief): reject or repair SQL that returns zero rows or an unreasonable result set; execute with `EXPLAIN` first; show the executed SQL to the user.
- **FR-13** Hybrid cascade (brief): (1) retrieve up to **100** contracts by structured criteria; (2) semantic search to keep the top **30–50** most similar to the RFP scope; (3) re-rank by relevance 0.5, vendor past performance 0.3 and contract success rate 0.2, keeping the top **10–15**. Weights are configurable and are the subject of an ablation.
- **FR-14** Optional cross-encoder re-ranker (e.g. `ms-marco-MiniLM-L-6-v2`) on the semantic stage, reporting the precision lift (required by Pillar 1). Verify it runs within the latency budget on CPU.

**Knowledge enrichment**

- **FR-15** **Derivative artifacts** (primary enrichment technique, per the brief's "essential"):
  - **competitive analysis matrix**: vendor, contract value, duration, vehicle, performance rating, key issues,
  - **risk assessment** per contract from performance reviews,
  - **regulatory checklist** extracted from the target RFP, with a per-vendor met / not met / unknown column.
- **FR-16** **RAPTOR-lite market summaries:** cluster contracts by NAICS, value band and region, and generate a summary per cluster (count, average value, average duration, top vendors, common issues), stored next to the records. Retrieve summaries for "big picture" questions. Counts and averages must be **computed in SQL**, with the LLM (if any) only phrasing them.

**Query and response intelligence**

- **FR-17** Request-side guardrails and plausibility checks (brief): flag a value range above the realistic single-award ceiling (brief: rarely above $10B), flag a NAICS code that does not fit the stated scope (IT mapped to construction), flag impossible date ranges, and reject off-topic, adversarial or prompt-injection input.
- **FR-18** Query transformation (switchable for measurement): narrative to structured constraints (e.g. "$5 million" to 3M–7M band, "IT infrastructure" to NAICS 541511/541512, "Northeast" to a state list, "GSA schedule" to a vehicle value). Optionally add HyDE or query decomposition.
- **FR-19** Grounded response: every figure, vendor and contract in the answer carries a citation to a SQL result (query ID plus row IDs) or a chunk (RFP section, review ID). Format follows the brief's example ("The average contract value was $4.3M (FPDS, FY2023–2024 analysis)").
- **FR-20** Response-side guardrails: numbers in prose must equal the SQL aggregate, otherwise the sentence is suppressed. Synthetic content is always labelled. Vendor-level claims about performance say "no data" when none exists. Abstain when the structured filters return too few rows.
- **FR-21** Optional semantic cache for repeated market queries; report hit rate and latency saved (brief: optional but encouraged, and the affinity table marks it ✓✓ for this project).

**Retrieval Laboratory and UI**

- **FR-22** Streamlit or Gradio app: query box, "upload RFP" tab, editable parsed constraints, shown SQL, ranked table, artifact tabs (matrix, summary, risks, checklist), and CSV/Excel export of the matrix.
- **FR-23** A lab view with side-by-side modes: SQL-only, semantic-only, hybrid, hybrid + cascade, hybrid + cascade + cross-encoder.
- **FR-24** A live scoreboard (see 3.4) and a "value counter" panel (time to brief vs the 20-hour baseline).
- **FR-25** Graceful degradation: a visible indicator shows whether the LLM is used, cached or bypassed, and the same demo queries run in fallback mode.

### 3.4 MVP evaluation requirements

| Item                                              | MVP target                                                                                                                                                                                                                                                                                                                                              |
| ------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Test set                                          | **40+ queries** (stretch 50): 30 gold NL-to-SQL pairs plus 15 RFP-to-contracts relevance cases (some overlap allowed). Define metrics before building                                                                                                                                                                                                   |
| SQL accuracy                                      | Exact-match or **execution-result equivalence** against gold SQL. Brief reference: 70–85% with fine-tuning on 100–200 queries. MVP expectation is lower for few-shot; report honestly                                                                                                                                                                   |
| Retrieval relevance                               | nDCG@10 and P@5/P@10, plus Recall@k and MRR, on the labelled RFP cases (brief: relevance rated 1–5 by procurement experts; MVP uses team labels on a 0–3 scale, **state that no expert review was done** unless it was)                                                                                                                                 |
| False positive rate                               | Precision at several ranking thresholds (brief): share of suggested contracts that are irrelevant                                                                                                                                                                                                                                                       |
| Router accuracy                                   | Structured / semantic / hybrid classification accuracy on the test set (Pillar 4). At least one query must need both SQL and text                                                                                                                                                                                                                       |
| Competitive-intelligence QA                       | Spot-audit average prices, counts and top vendors in the market summaries against direct SQL, and against a published market report if one is found (**verify**)                                                                                                                                                                                        |
| Faithfulness                                      | 100% of numeric claims traceable to a SQL result. Report the share of sentences fully grounded (LLM-as-judge or NLI)                                                                                                                                                                                                                                    |
| Human rubric                                      | 20+ queries scored on correctness, completeness, clarity, citation quality                                                                                                                                                                                                                                                                              |
| Experiments (proposed, not numbered in the brief) | 1. SQL-only vs semantic-only vs hybrid vs hybrid + cascade<br>2. Text-to-SQL: slot-filling fallback vs few-shot LLM, with and without validator<br>3. Cascade weights (0.5/0.3/0.2 vs semantic-only) and cross-encoder lift<br>4. Section-based vs fixed-window RFP chunking<br>5. With vs without RAPTOR-lite summaries on "market overview" questions |
| Ablation                                          | Disable, one at a time: query transformation, validator, cascade re-rank, summaries, guardrails. Report the quality delta                                                                                                                                                                                                                               |
| Latency                                           | SQL answer < 2 s, full analysis pack < 10 s on the laptop with fallback (no LLM). With a local 3B–7B model, report actual numbers and note CPU slowness                                                                                                                                                                                                 |
| Business metric                                   | **Time to market brief** against the brief's 20-hour manual baseline (target 5 hours). In the MVP this is an **estimate** from a timed scripted run plus a stated manual-effort assumption, not a measured user study                                                                                                                                   |
| Honesty                                           | `FAILURES.md` with at least 5 failure cases (wrong NAICS mapping, bad SQL, region mapping errors, stale contracts) and diagnosis                                                                                                                                                                                                                        |

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                                             |
| ----- | --------------------------------------------------------------------------------------------------------------------------------------- |
| NFR-1 | Runs on one laptop: CPU only, 16 GB RAM, no GPU, no paid service. LLM is optional (Ollama or a cheap API) with deterministic fallbacks  |
| NFR-2 | One-command setup: `make setup`, `make index`, `make demo`, `make eval`, with pinned dependencies, fixed seeds and an as-of date        |
| NFR-3 | Data download is scripted, cached and checksummed. A small **bundled sample** (e.g. 2K contracts, 3 RFPs) allows a demo without network |
| NFR-4 | Database access is read-only, parameterised and allow-listed. No generated SQL can modify data                                          |
| NFR-5 | Every answer is auditable: SQL text, row IDs, source URLs, data extraction date                                                         |
| NFR-6 | Index build under ~30 min and index + DB under ~5 GB on disk. Query-time RAM under ~6 GB with an LLM, under ~2 GB without               |
| NFR-7 | Uploaded RFPs stay local. No proprietary data leaves the machine unless the user enables an external API                                |

### 3.6 MVP demo script (acceptance test, ~8 minutes)

1. **Setup (30 s):** show the dashboard: 50K contracts, 15 RFPs, index sizes, "no GPU, no cloud".
2. **Plain English to SQL:** "Show me all SAIC contracts over $10M from the Department of Defense in the past 3 years." The SQL, result table and citations appear. (If the MVP agency is not DoD, use an equivalent vendor and agency from the loaded data.)
3. **The hard one:** "$5M IT infrastructure contract in the Northeast, similar contracts, past 2 fiscal years." Show the parsed constraints (value band, NAICS 541511/541512, state list), the cascade (100 to 30 to 10), and the ranked list with vendor performance.
4. **Paste an RFP:** upload a real SAM.gov RFP. The extracted profile (scope, value, dates, evaluation weights, CMMC or clearance requirements) appears in seconds, then the matching historical contracts.
5. **Analysis pack:** competitive matrix, market summary ("N contracts, average $X, top vendors, common issues"), risk notes and regulatory checklist. Export to Excel.
6. **Guardrail moment:** "Find me a $50B IT contract" is flagged as implausible. A prompt-injection attempt and an off-topic question are refused.
7. **Scoreboard:** Text-to-SQL accuracy with and without validator and few-shot examples, nDCG@10 for SQL-only vs semantic-only vs hybrid + cascade, and the faithfulness percentage.
8. **Business value close:** the counter shows minutes for the pack against the 20-hour manual baseline, with the assumptions on screen.

### 3.7 MVP definition of done

- [ ] `make setup && make index && make demo` works from a clean clone on a 16 GB CPU-only laptop. A bundled sample works offline.
- [ ] Router, Text-to-SQL (with fallback), validator, hybrid cascade and guardrails are all demoed.
- [ ] At least one enrichment technique (derivative artifacts) is built and measured. RAPTOR-lite summaries are included.
- [ ] Gold set of 30+ NL-to-SQL pairs and 15 RFP relevance cases, with metrics for SQL accuracy, nDCG@10, router accuracy and faithfulness.
- [ ] Ablation table and experiments 1–5 each have a table, a chart and a conclusion.
- [ ] Synthetic data is labelled everywhere. Failure analysis and the "no expert review" caveat are documented.
- [ ] A 2-minute backup screen recording.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus

- FPDS / SAM.gov award data at scale (2M+ rows, 5–10 years, 100+ fields), vendor master data, agency and NAICS tables, GSA schedule and 8(a) directory data, and 50–100 published RFPs with expert relevance labels.

### 4.2 Retrieval architecture (Pillar 1)

- Structural chunking (RFP by section, contract as a row).
- Compare at least two embedding models. A model fine-tuned on FPDS contracts and RFPs is suggested in the brief (so that "IT infrastructure management" sits close to "information technology systems administration").
- Hybrid SQL + dense + BM25, with the three-stage cascade and a cross-encoder. Report the precision lift from re-ranking.

### 4.3 Knowledge enrichment (Pillar 2)

- RAPTOR-style cluster summaries and the three derivative artifacts, with measured gains on specific question types.
- **GraphRAG:** the brief's affinity table marks it required-but-secondary, with no design in the chapter. **Open item to confirm with the course team:** whether a lightweight vendor / agency / NAICS / certification graph (for multi-hop questions such as "which vendors have won with both agency A and agency B under 8(a)") is expected, or whether RAPTOR plus artifacts satisfies the enrichment requirement. A small `networkx` graph built from the tables is the proposed option.

### 4.4 Query and response intelligence (Pillar 3)

- Query transformation measured against the raw query. Guardrails on value, NAICS and dates. Source-attributed responses and a faithfulness score. Semantic cache with hit rate and latency saved.

### 4.5 Structured bridge (Pillar 4)

- Text-to-SQL over the full schema, fine-tuned on 100–200 annotated queries (brief: 70–85% exact match) with semantic validation. Router accuracy reported on a test set. At least one question needs both SQL and RFP text.
- **Open item:** the brief requires Text-to-SQL, so the MVP's rule-based slot-filling is only a fallback. Confirm whether the course team accepts few-shot prompting without fine-tuning for the MVP.

### 4.6 Evaluation (Pillar 5)

- 50–100 RFPs with expert-identified relevant contracts, 50 gold NL-to-SQL pairs, 50+ held-out queries, faithfulness, 20+ human-rated queries, ablations, and the brief's business metrics: time to RFP (20 h to 5 h), bid win rate and cost savings from reduced re-bidding or protests (these need a pilot, so they are described, not measured, unless real users are available).

### 4.7 Expected findings to confirm or refute

- Structured filters dominate recall, and semantic scope matching dominates precision among filtered contracts.
- The cascade with vendor-quality weights improves nDCG over semantic-only, but only if performance data is reliable (**verify**: sparse performance data may erase the gain).
- Few-shot Text-to-SQL is competitive on simple filters and weak on joins and region or NAICS mapping. Validators recover a measurable share of errors.
- Cluster summaries help "market overview" questions that row-level retrieval misses.
- Brief's outcome claim: an officer drafts an RFP **3–4x faster** than manual research.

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
- Use RabbitMQ according to the project-specific queue decision below. Consumers must be restart-safe, acknowledged, horizontally scalable and idempotent.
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
 FPDS/USAspending CSV ─► clean/normalise ─► PostgreSQL/DuckDB (contracts, vendors, agencies, naics, vehicles)
 contract descriptions ─► BM25 (PostgreSQL full-text search) + Qdrant (bge-small/e5-small)
 RFP PDFs ─► section parser ─► profile extractor (regex/NER [+ LLM]) ─► RFP profile + section chunks
 reviews (synthetic) ─► chunks ─► risk notes;  clusters ─► RAPTOR-lite summaries

 query / RFP ─► request guardrails + plausibility ─► query transformation (constraints)
   ─► router (sql | semantic | hybrid)
   ─► Text-to-SQL (few-shot LLM | slot-filling fallback) ─► validator ─► candidates (<=100)
   ─► semantic + BM25 re-rank (<=30-50) ─► score 0.5 sem + 0.3 vendor + 0.2 success (<=10-15)
   ─► artifact builder (matrix, summary, risks, checklist) ─► grounding + response guardrails ─► UI
```

Suggested stack: Python 3.11, PostgreSQL or DuckDB, `pandas`, PyMuPDF, `sentence-transformers`, `qdrant-client`, `rank_bm25` or PostgreSQL full-text search, `scikit-learn` (clustering), optional Ollama (a small code-capable model for SQL; **verify** speed on CPU), Streamlit or Gradio, `openpyxl` for export.

## 6. Datasets and models (from the brief)

- FPDS: `sam.gov/data-services` or `api.fpds.gov` (2M+ contracts over 10 years, 100+ fields, free, 1–2 month lag). **Verify current access**; USAspending.gov is a likely substitute.
- SAM.gov: <https://sam.gov> (entity data, certifications, API access free; Opportunities for published RFPs).
- NAICS: Census Bureau, `census.gov/naics`.
- SBA 8(a) Directory: `sba.gov`.
- GSA schedule data: `gsaadvantage.gov` (being moved to GSA eLibrary; **verify**).
- Agency portals (GSA, DoD, NIH, NSF) for RFPs. Sensitive RFPs may not be fully public.
- Starter dataset (brief): one fiscal year (e.g. FY2024) for a single large agency (DoD or GSA), 50K–200K contracts, plus 50–100 RFPs and the related vendors.
- Models: not specified in the brief beyond a fine-tuned embedding model and a Text-to-SQL model. Suggested: `bge-small-en-v1.5` / `e5-small`, `ms-marco-MiniLM-L-6-v2`, a small local instruct or code model via Ollama (**all suggestions, not from the brief**).

## 7. Risks and mitigations

| Risk                                                          | Mitigation                                                                                                       |
| ------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| Hallucinated SQL or wrong results                             | Schema-constrained prompts, read-only allow-listed execution, validator, shown SQL, deterministic fallback       |
| Wrong NAICS or region mapping                                 | Curated mapping tables, plausibility guardrails, a labelled mapping test, visible editable constraints           |
| No real performance reviews (CPARS)                           | Use synthetic narratives clearly labelled. Flag results that depend on them. Seek real data for the full project |
| Data access or schema changes (FPDS to SAM.gov / USAspending) | Pin extracts and checksums, bundle a small sample, document the field map                                        |
| Stale or irrelevant old contracts                             | As-of date, age filter and a visible fiscal year on every row                                                    |
| LLM too slow on CPU                                           | Slot-filling fallback, a small model, caching, a pre-warmed demo path                                            |
| Over-claiming the business benefit                            | Present the 20-hour to 5-hour figure as the brief's baseline and the MVP time as an estimate, not a user study   |
| Sensitive data in uploaded RFPs                               | Local processing by default, no external API unless the user opts in                                             |
| Scope creep (100+ fields, 2M rows)                            | Fixed MVP slice of 50K rows and ~30 fields. Scale-out reserved for the full capstone                             |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                                                                                                        |
| ----- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MVP   | A CPU-only laptop demo turns natural language and a pasted RFP into validated SQL, a ranked list of similar contracts, and a cited competitive analysis pack, with a live scoreboard, ablation and a time-to-brief value metric. |
| Full  | All experiments reported on the full corpus with expert-labelled RFPs, 50 gold SQL pairs, faithfulness, human rubric, ablations, failure analysis and the brief's business metrics. An officer can draft an RFP 3–4x faster.     |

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

Use these specialist roles for Procurement Analyst:

1. **PLAN_AGENT:** RFP constraint parsing, Text-to-SQL validation, vendor/contract comparison, artifact synthesis and procurement guardrail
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

## Queue-based production decision: Procurement Analyst

### Queue assessment

**Recommended production choice:** RabbitMQ primary for award and RFP batch jobs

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
    Work[Procurement Analyst workload] --> Q1{Continuous high-volume event stream?}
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
