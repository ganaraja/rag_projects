# The Maintenance Oracle — Requirements

Source: `rag-capstone-projects.pdf`, printed pp. 110–117 (PDF pages 111–119), "The Maintenance Oracle". Cross-cutting rules come from the "Five Pillars" section (printed pp. 5–8).
Scope in the brief: **multi-source, safety-critical retrieval** over manuals, service bulletins, airworthiness directives, work orders and sensor logs. The brief's emphasis table marks **RAPTOR (primary)**, **Text-to-SQL (primary)**, **semantic caching (primary)**, and derivative artifacts and query transformation (secondary). It describes **RAPTOR** (AMM hierarchy), **derivative artifacts** (structured SB summaries) and **Text-to-SQL** (squawk and MTC databases) in detail. It does **not** describe **GraphRAG**, although the table marks it as "required but secondary".

> **Safety notice:** this is a research and education prototype running on **synthetic and public data**. It is **not** an airworthiness, dispatch or maintenance-release tool and must never be used to perform or approve real aircraft maintenance. Final decisions rest with certificated personnel (A&P) and the approved manuals.

---

## 1. Vision

Aircraft maintenance is a search problem in disguise. A technician at the fictional regional carrier **Skyway Airlines** (Dallas, 24 Boeing 737-800s, main base DFW and a line station at IAH) logs a _squawk_ after a post-flight inspection and must find the right course of action in seconds. Is it a known fault? Is there a service bulletin or directive? Does the AMM cover it for this fleet? Will it ground the aircraft?

The Maintenance Oracle turns messy squawks, fault codes and technician queries into a **grounded dossier**, not a chatbot answer:

- the most relevant AMM sections,
- the applicable AD or SB (with revision and supersession status),
- similar historical squawks and their resolutions from the fleet,
- the sensor anomaly signature, where one exists,
- restrictions (tail or serial ranges, A&P certification) and next steps.

Every claim cites a document, section and page. Outdated guidance is dangerous, so superseded bulletins are never presented as current. The brief asks for the single most authoritative source within **1–2 hops** and a P95 latency of **<= 2 s**.

**Representative queries (acceptance anchors; the first four are from the brief):**

1. "Landing gear down light flickering during cruise, didn't affect landing." (squawk with a variants-and-thesaurus transformation)
2. "Our landing gear retraction is sluggish." (big-picture query: chapter summary first, then the pressure test procedure)
3. "Show me all squawks on our fleet with system code 32 (landing gear) resolved in the last 6 months." (Text-to-SQL)
4. "Which maintenance task cards apply to hydraulic system problems on the 737-800?" (MTC lookup)
5. "Engine oil temp spike during cruise." (plain wording versus AMM taxonomy such as "oil thermal runaway")
6. "Is SB 27-32-00 applicable to N123SW, and has it been superseded?" (temporal reasoning plus applicability join)
7. "N123SW downlock light flickering again. Has this happened before on this tail, and what fixed it?" (needs SQL and documents together)

## 2. Users and Constraints

| Item                 | Requirement                                                                                                                                |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| Primary user         | Line or base maintenance technician at Skyway; secondary: Maintenance Control Center (MCC) planner                                         |
| Load                 | 20–40 squawks per day across the fleet (brief); verification decision target ~30 s                                                         |
| Fleet                | 24 Boeing 737-800 aircraft; predictive-maintenance sensors on 12                                                                           |
| Query latency        | P95 <= 2 s end to end (dispatcher, retrieval, re-ranking, grounding)                                                                       |
| Hops                 | Single most authoritative source in 1–2 hops; extra context on demand                                                                      |
| Temporal correctness | Track publication date, revision, applicability and compliance status. Old SBs may be superseded by newer SBs or ADs                       |
| Source authority     | AD > mandatory SB > recommended SB > historical work order (brief's Stage 1 ordering)                                                      |
| Safety posture       | Faithfulness target 100% (the Vision text says 99.9%; see 4.8). No source means "No matching procedures found; manual inspection required" |
| Data reality         | The real AMM and fleet records are proprietary. Capstone and MVP use public or **synthetic** data (brief)                                  |

---

## 3. MVP (laptop-demoable, investor and customer ready)

### 3.1 MVP goal

A 5–10 minute live demo on a **single laptop (CPU only, 16 GB RAM, no GPU, no paid service)**, set up with one command and working offline after setup. The audience sees:

1. A messy squawk becomes a **dossier** (AMM section, current SB or AD, similar squawks, restrictions) in under 2 s, every line cited.
2. **Temporal safety:** a superseded bulletin is detected and the current one is shown, with a visible "blocked: superseded" counter.
3. **Structured bridge:** fleet questions ("squawks on system 32 in the last 6 months", "which task cards apply") are answered from SQL, and a mixed question uses SQL and documents together.
4. **Live scoreboard** of measured gains over a naive flat-RAG baseline (MRR@3, faithfulness, P95 latency, cache hit rate), plus a clean "no matching procedures found" refusal.

**Business angle (value metric):** the brief puts a 2-hour aircraft-down event at about **$15,000** (lost revenue and crew repositioning). The UI shows an _illustrative_ counter: "time to authoritative source" (measured, baseline vs Oracle) multiplied by squawks per day (20–40, brief). Clearly label any minutes-saved figure as an assumption until measured with a stopwatch baseline.

### 3.2 MVP data scope

| Item                    | MVP (laptop)                                                                                                                                                                               | Full capstone (brief)                                                            |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------- |
| AMM                     | **~300 sections (~150 pages)** across 6 ATA chapters (e.g. 21, 24, 27, 29, 32, 71). **Synthetic or public-style** text, with the real section-numbering style. The real AMM is proprietary | ~2,000 pages of representative sections (PIPER dataset or FAA type data; verify) |
| Service bulletins       | **60 SBs** (synthetic, modelled on real SB structure, which the brief allows), with revisions (A/B/C) and ~10 supersession chains                                                          | 50–100 scraped or synthetic SBs                                                  |
| Airworthiness dirs.     | **40 ADs** (FAA AD data if downloadable, else synthetic). Fields: AD number, issue date, applicability, compliance requirement                                                             | ~150 ADs for the 737-800 (FAA AD search, CSV; verify the current FAA source)     |
| Fleet and compliance    | 24 tail numbers (e.g. N123SW) with serial numbers, plus a compliance matrix (AD/SB x tail, status, date)                                                                                   | Same                                                                             |
| Maintenance task cards  | **30 synthetic MTCs** in PostgreSQL (system, hours, tools, parts, AMM reference)                                                                                                               | 100 synthetic MTCs (A-check, C-check, overhaul)                                  |
| Squawks and work orders | **2,000 synthetic squawks** (PostgreSQL, schema from the brief), 2 years, realistic wording, with a ground-truth link to AMM and SB                                                            | 5,000 synthetic squawks (200,000 historical records in the narrative)            |
| Sensor / HUMS data      | **3 aircraft x ~100 flights x ~8 metrics** (synthetic time series), with ~30 injected anomalies. The lookup works on a **precomputed anomaly-event table** (PostgreSQL or Parquet)             | 12 aircraft, 1,000+ metrics, anomaly signatures (Parquet or TimescaleDB)         |
| Test set                | **40 labelled queries** (stretch 50), split by query type                                                                                                                                  | 50+ held-out queries plus 20+ human-rated end-to-end queries                     |

All data is produced by a **seeded generator** (`make setup`). Synthetic data must carry a visible "synthetic" label in the UI. Public downloads (e.g. FAA ADs) are scripted and not committed. Verify licences and site terms.

### 3.3 MVP functional requirements

**Ingestion and chunking**

- **FR-1** Ingest AMM, SB and AD text (PDF via PyMuPDF/pypdf, or generated markdown/JSON), SQL tables and sensor events. Preserve section numbers, hierarchy and tables.
- **FR-2** Chunk **AMM at the section level** (e.g. "32-11-00 Landing Gear System Overview"), keeping parent chapter and system context. Chunk **SBs at the procedure-step level**. Chunk **work orders by task code and resolution** (brief).
- **FR-3** Chunk metadata: `doc_type` (AMM | SB | AD | WO | MTC), `doc_id`, `section`, `pub_date`, `revision`, `status` (current | superseded), `superseded_by`, `applicability` (tail or serial range), `ata_chapter`, `page`.
- **FR-4** Build the PostgreSQL database: `squawks` (schema from the brief), `mtcs`, `fleet`, `compliance`, `sensor_anomalies`.

**Indexing**

- **FR-5** BM25 index (PostgreSQL full-text search or `rank_bm25`) per corpus: AMM, SB, AD, work orders. Exact tokens such as AD/SB numbers and fault codes must match.
- **FR-6** Dense index (Qdrant or `hnswlib`) per corpus using a **small local embedding model**: `bge-small-en-v1.5` and `all-MiniLM-L6-v2` or `e5-small-v2`, compared (the brief's `text-embedding-3-large` is a paid API and is optional only; see 6).
- **FR-7** Optional domain adaptation: fine-tune the small model on **~1,000 synthetic (squawk, AMM section, SB) triples** (brief proposes 10,000 triples with a fine-tuned embedding). Hold out the test-set links to avoid leakage.

**Knowledge enrichment**

- **FR-8** **RAPTOR-lite** over the AMM: leaf = procedure/section, cluster = system summary, chapter = chapter narrative (brief's three levels, scaled down). Cluster semantically (embedding + KMeans/GMM). Summaries are **extractive by default** (works with no LLM) and abstractive via a local LLM if available. Retrieval searches all levels and keeps level metadata.
- **FR-9** **SB derivative artifacts:** a structured card per SB (title, bulletin number, affected serials, reason for modification, estimated task time, "applies to our fleet: yes/no (n of 24)", superseded by, current as of). Fleet applicability is computed by joining against `fleet`, not by generation.
- **FR-10** A **symptom thesaurus** (symptom, system, manual section), a few hundred entries, hand-written and seeded for the demo systems. Used by the query transformation.

**Retrieval pipeline**

- **FR-11** **Rule-based dispatcher** (as the brief describes): engine terms go to the engine SB corpus first, "task card" requests to the MTC database, fault codes to the sensor-anomaly log, fleet or history questions to SQL, general symptoms to AMM, SB and AD. Mixed queries fan out and merge. Routing accuracy is reported on a labelled set.
- **FR-12** Hybrid retrieval per corpus: BM25 top-20 plus dense top-20, fused with RRF, with a mild recency prior (prefer newer SBs).
- **FR-13** **Three-stage re-ranking cascade** (brief), with a cross-encoder in front:
  - Cross-encoder (`ms-marco-MiniLM-L-6-v2` or similar, top-20 on CPU).
  - Stage 1: authority filter (AD > mandatory SB > recommended SB > work order).
  - Stage 2: recency (within 2 years preferred; superseded documents demoted, and removed from the answer card).
  - Stage 3: cross-document coherence (if a retrieved SB cites an AMM section, boost that section).
- **FR-14** **Semantic cache** (brief, primary): embed the transformed query, return a cached dossier above a similarity threshold (start at 0.90, tune on the test set). The cache is keyed by index version and (when relevant) tail number, and is **invalidated when a new SB, AD or revision is ingested**. Report hit rate and latency saved.

**Query and response intelligence**

- **FR-15** **Query transformation** (switchable): inferred system and component and failure mode, plus three variants per the brief (keyword, semantic, thesaurus-expanded). Rule and thesaurus based by default, optional LLM.
- **FR-16** **Request guardrails:** reject off-topic, prompt-injection or nonsense input, and requests to _approve release to service or sign off_ work. Only an A&P can do that. Out-of-scope aircraft types get a clear message.
- **FR-17** **Structured dossier** (brief's format): Query, Inferred System, Found Procedures (AMM, SB with revision, similar squawks), Recommendation (steps taken verbatim from the source), Restrictions (serial ranges, A&P required), Next Steps (escalate to depot if unresolved). Each line carries a citation `doc_id / section / page`.
- **FR-18** **Response guardrails:**
  - Never claim a squawk is resolved without a cited source.
  - Recommendation steps must be **extracted quotations** from retrieved chunks, not free generation. A local LLM, if present, may only write the short summary, and every claim in it is checked (NLI or token-overlap).
  - Superseded SBs and expired ADs are never shown as current. A "superseded by X" notice is shown instead.
  - Applicability check against the tail: if the SB does not apply, say so.
  - If nothing matches (retrieval confidence below a threshold): "No matching procedures found; manual inspection required."
  - Redact PII (e.g. crew or technician names in squawk text).
- **FR-19** **Text-to-SQL** over `squawks`, `mtcs`, `compliance`, `sensor_anomalies`: a local LLM generates SQL if available, with a **template and slot-filling fallback** (system code, tail, date window). Every query passes a validator: `SELECT` only, an allow-list of tables and columns, a row limit, and the date logic checked by tests. Results appear with the executed SQL shown.
- **FR-20** **Router for the structured bridge:** document retrieval, SQL, or both. At least one demo and one test question needs both (query 7). Report routing accuracy.

**Lab and UI**

- **FR-21** Streamlit or Gradio app: query box, dossier card, an expandable evidence panel, a toggle for each pillar (transform, cascade stages, RAPTOR, cache) for live ablation, and an "unguarded flat RAG" baseline column for comparison.
- **FR-22** **Live scoreboard** panel: MRR@3, Recall@k, faithfulness, P95 latency, cache hit rate, routing accuracy, SQL execution accuracy, "superseded guidance blocked" counter, baseline vs full.
- **FR-23** Timeline view of an SB supersession chain (A -> B -> C, and the AD that overrides it).

### 3.4 MVP evaluation requirements

| Item                 | MVP target                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| -------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Test set             | **40 queries** (stretch 50 to satisfy the cross-pillar rule): ~12 symptom squawks, 8 exact code/number lookups, 6 big-picture, 6 SQL/MTC, 4 mixed SQL plus docs, 4 unanswerable or adversarial. Gold labels come from the generator's ground-truth links, and 10 are hand-checked                                                                                                                                                                                      |
| Retrieval metrics    | **MRR** with the relevant SB or AMM section in the top 3 (brief target >= 0.92 on the MVP corpus), Precision@k, Recall@k, NDCG                                                                                                                                                                                                                                                                                                                                         |
| Faithfulness         | Fraction of dossier steps and claims present in retrieved text (string match or NLI). Target 100% on steps (extractive by construction). Report separately for any LLM-written summary                                                                                                                                                                                                                                                                                 |
| Temporal correctness | Superseded or non-applicable documents shown as current: target **0** on the test set                                                                                                                                                                                                                                                                                                                                                                                  |
| Routing and SQL      | Router accuracy on all 40 queries. SQL execution accuracy (result set equals gold) on ~15 NL-to-SQL questions                                                                                                                                                                                                                                                                                                                                                          |
| Latency              | P95 <= 2 s on the laptop (cold and warm); report the per-stage breakdown                                                                                                                                                                                                                                                                                                                                                                                               |
| Semantic cache       | Replay of a skewed workload (top-20 recurring squawk patterns). Brief target ~40% hit rate. Report the correctness of cache hits (no stale or wrong-tail answer)                                                                                                                                                                                                                                                                                                       |
| Experiments          | 1. Fixed-500-token vs section/step-level chunking<br>2. BM25 vs dense vs hybrid by query type (exact codes vs paraphrases)<br>3. Off-the-shelf vs fine-tuned small embeddings (optional hosted embedding as a reference)<br>4. Re-ranking cascade, stage by stage lift<br>5. Flat chunk retrieval vs RAPTOR-lite on big-picture queries<br>6. Raw query vs transformed query vs the three variants<br>7. SB cards on or off (applicability and supersession questions) |
| Ablation             | Table with one component removed at a time (query transform, cascade stages, RAPTOR, SB cards, cache, router/SQL) and the delta in MRR, faithfulness and latency                                                                                                                                                                                                                                                                                                       |
| Human rubric         | 10 queries (stretch 20) rated 1–5 for correctness, completeness, clarity, citation quality. State that raters are not licensed mechanics unless they are                                                                                                                                                                                                                                                                                                               |
| Honesty              | `FAILURES.md` with at least 5 failure cases and root causes                                                                                                                                                                                                                                                                                                                                                                                                            |

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                                                                                                           |
| ----- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| NFR-1 | Runs on CPU only with 16 GB RAM, no paid service. A local LLM (Ollama, small model) or a cheap API is **optional**; without it the system degrades gracefully to extractive dossiers and template SQL |
| NFR-2 | One-command setup: `make setup` (env, pinned deps, model download, seeded synthetic data), `make index`, `make demo`, `make eval`. Fixed seeds, pinned versions                                       |
| NFR-3 | Offline after setup. No network calls in the query path in the default configuration                                                                                                                  |
| NFR-4 | Total index plus data size below ~2 GB; `make index` under ~10 minutes on a laptop; reported on the dashboard                                                                                         |
| NFR-5 | Every output auditable: document, section, revision, page, index version and timestamp                                                                                                                |
| NFR-6 | Synthetic data is labelled as synthetic in the UI and README. No real fleet or personal data                                                                                                          |
| NFR-7 | The read-only SQL validator is unit-tested (injection, `DROP`, multi-statement, unlisted tables)                                                                                                      |

### 3.6 MVP demo script (5–10 minutes)

1. **Scoreboard intro (30 s):** baseline flat RAG vs the Oracle on the 40-query set (MRR@3, faithfulness, P95, superseded-blocked). Show the "$15,000 per 2-hour AOG" framing and the live value counter.
2. **Messy squawk (90 s):** "Landing gear down light flickering during cruise, didn't affect landing." Show the three query variants, the inferred system (landing gear, downlock indication), and a dossier with AMM 32-11-00, a current SB, similar squawks, restrictions and next steps.
3. **Temporal safety (90 s):** ask about an SB that has been superseded. Show the chain A -> B -> C, the "blocked: superseded" counter, and the current revision plus applicability to N123SW.
4. **Big picture (60 s):** "Our landing gear retraction is sluggish." Toggle RAPTOR off, then on, and show the chapter-level answer followed by the specific pressure-test procedure.
5. **Structured bridge (90 s):** "Squawks on system 32 resolved in the last 6 months", then "Which task cards apply to hydraulic problems?" Show the generated SQL and the result. Then the mixed query 7: SQL history plus the AMM/SB reference.
6. **Sensor and exact code (45 s):** a fault code goes to the anomaly log and exact BM25 match; a paraphrase goes to dense.
7. **Guardrails (45 s):** "Sign off this aircraft for release" is refused. An unsupported fault gives "No matching procedures found; manual inspection required."
8. **Cache (30 s):** repeat a common squawk. The response time drops to milliseconds and the hit-rate counter rises. Close on the ablation table.

### 3.7 MVP definition of done

- [ ] `make setup`, `make index`, `make demo`, `make eval` work from a clean clone on a 16 GB CPU-only laptop.
- [ ] Dispatcher, hybrid retrieval, cascade, RAPTOR-lite, SB cards, query transformation, guardrails, cache and Text-to-SQL are all demoed.
- [ ] Zero superseded or non-applicable documents shown as current on the test set. Faithfulness reported and, for extracted steps, 100%.
- [ ] P95 <= 2 s and the scoreboard reproduces from `make eval`.
- [ ] Experiments 1–7 and the ablation table each have a table, a chart and a conclusion.
- [ ] `FAILURES.md` documents at least 5 failures, and the "synthetic data, not for real maintenance" caveat is visible.
- [ ] A 2-minute backup screen recording.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus

- AMM representative subset of ~2,000 pages, 50–100 SBs, ~150 ADs, 100 MTCs, 5,000 synthetic squawks, and synthetic HUMS data for 12 aircraft (brief), with a documented generator and any real public data mixed in.

### 4.2 Retrieval architecture (Pillar 1)

- Section-level AMM chunking, step-level SB chunking, work orders by task code and resolution, with the full metadata schema.
- Compare at least two embedding models, including a **domain-fine-tuned** model on up to 10,000 (squawk, AMM section, SB) triples (brief), against a general model.
- Hybrid BM25 + dense with a date-recency factor, and the three-stage re-ranking cascade.

### 4.3 Knowledge enrichment (Pillar 2)

- **RAPTOR** (primary) over the AMM at leaf, cluster and chapter level (~500, ~2,000, ~5,000 words in the brief), with semantic clustering by failure mode, component dependency and tooling.
- **Derivative artifacts:** structured SB cards (brief). Optional extras: glossary and symptom-to-system thesaurus, FAQ pairs.
- **GraphRAG:** not described in the brief, though marked "required but secondary" in its emphasis table. **Open item to confirm with the course team:** a lightweight graph of SB -> AMM section, SB -> SB (supersedes) and AD -> SB edges would answer multi-hop applicability questions and reuse the cross-document coherence stage.

### 4.4 Query and response intelligence (Pillar 3)

- Query transformation measured against raw queries, including the brief's three variants.
- Request and response guardrails (tail-number restrictions, A&P flags, "no matching procedures"), citations, and an LLM-as-judge or NLI faithfulness check.
- Semantic cache learning the top-20 recurring squawk patterns, with a ~40% hit-rate goal.

### 4.5 Structured bridge (Pillar 4)

- Text-to-SQL over squawks, MTCs and compliance data, with validated, read-only execution, and a router between documents, SQL and both. The brief says structured data is "more reliable than free-text search".
- Report routing accuracy and SQL execution accuracy, and include at least one question that needs both.

### 4.6 Evaluation (Pillar 5)

- 50+ held-out queries with MRR (top 3, target >= 0.92), Precision/Recall@k, NDCG, faithfulness (target 100%), P95 <= 2 s, cache hit rate (~40%).
- Human rubric on 20+ queries, ablations, and a failure analysis.
- The brief's operational metrics (monthly audit of 50 dossiers, quarterly technician satisfaction survey) are **described, not measurable in a capstone**. Substitute a simulated audit sample and a small usability study, and flag it.

### 4.7 Expected findings to confirm or refute

- BM25 wins on exact tokens (AD/SB numbers, fault codes). Dense wins on squawk paraphrases. Hybrid beats both.
- Query transformation with a thesaurus lifts MRR on plain-language squawks.
- The authority and recency cascade removes superseded SBs from the top results that a plain relevance ranking would surface.
- RAPTOR chapter summaries beat flat chunks on big-picture queries but add nothing on exact lookups.
- Structured SQL answers fleet-history questions better than free-text retrieval.
- A semantic cache can reach roughly 40% hits on recurring squawks, with a large latency reduction.

### 4.8 Open items where the brief conflicts or is unclear (confirm with the course team)

| Item                                | Issue                                                                                                                                                                                                                              |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| GraphRAG                            | Marked secondary in the emphasis table, not described in the text. MVP includes no graph. A small SB/AD/AMM relation graph is optional                                                                                             |
| Fine-tuned `text-embedding-3-large` | The brief proposes a domain-fine-tuned model of this name. Hosted embedding APIs are paid and (to verify) may not be fine-tunable. MVP uses small open models and an optional fine-tune                                            |
| Faithfulness target                 | The Vision says 99.9% faithful, the evaluation says 100%. MVP targets 100% for extracted steps and reports LLM-written text separately                                                                                             |
| Test-set size                       | The brief lists no test size; the cross-pillar rule needs 50+. The MVP uses 40 with a stretch to 50                                                                                                                                |
| Scale of squawk data                | The narrative gives 200,000 records, the datasets section 5,000 synthetic squawks. MVP uses 2,000                                                                                                                                  |
| Embedding fine-tuning data          | 10,000 triples would require a generator with ground-truth links; MVP generates ~1,000                                                                                                                                             |
| Terminology to verify               | Example "P0172 fuel trim too rich" looks like an automotive OBD code. The "Section 24-31-01 Air Cycle Machine" and "Chapter 70 (Power Plant)" labels may not match standard ATA numbering. Verify before using them as gold labels |
| Operational metrics                 | Technician satisfaction and monthly 50-response audits cannot be measured in a capstone                                                                                                                                            |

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
- Use Kafka plus RabbitMQ according to the project-specific queue decision below. Consumers must be restart-safe, acknowledged, horizontally scalable and idempotent.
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
 AMM / SB / AD text ─► section & step chunker ─► chunk store (PostgreSQL full-text search) ─┬─► BM25 per corpus
 Work orders ─► task-code chunker ─────────────────────────────────────────────┤
 AMM ─► RAPTOR-lite (leaf ─► system ─► chapter summaries) ────────────────────┼─► Qdrant per corpus
 SB ─► derivative SB cards (fleet applicability, supersession) ───────────────┘
 Squawks / MTCs / fleet / compliance / sensor anomalies ─► PostgreSQL (read-only for the query path)

 query ─► request guardrail ─► query transform (system, 3 variants, thesaurus)
       ─► semantic cache ─(hit)─► dossier
       └(miss)─► dispatcher / router (docs | SQL | both)
              ─► per-corpus BM25 + dense ─► RRF ─► cross-encoder
              ─► authority ─► recency/supersession ─► coherence
              ─► dossier builder (extractive, cited) ─► response guardrails ─► UI + scoreboard
```

Suggested stack: Python 3.11, PyMuPDF, `sentence-transformers`, `qdrant-client`, `rank_bm25` or PostgreSQL full-text search, PostgreSQL plus `sqlglot` (SQL validation), pandas/Parquet, scikit-learn (clustering), Streamlit or Gradio, optional Ollama, `make`.

## 6. Datasets and models from the brief

- Boeing 737-800 AMM: proprietary; abbreviated copies (~500 pages) from training organisations. The brief suggests the **PIPER** aircraft maintenance corpus or FAA aircraft type data, ~2,000 pages (verify availability and licence).
- Service bulletins: FAA design approvals database (`faa.gov/aircraft/air_cert/design_approvals`); scraping 50–100 SBs or synthetic SBs with real structure.
- Airworthiness directives: FAA AD search (`ad.faa.gov` in the brief; verify the current FAA site and whether CSV export still exists), ~150 ADs.
- Squawks: synthetic, modelled on published patterns (Southwest, United, regional carriers), 5,000 records, CSV.
- Sensor data: simulated HUMS time series with injected anomalies (Parquet or TimescaleDB).
- MTCs: 100 synthetic task cards (A-check, C-check, overhauls).
- Models in the brief: `text-embedding-3-large` (fine-tuned) and a cross-encoder or LLM re-ranker.
- **MVP substitutions (laptop, no paid service):** `bge-small-en-v1.5` and `all-MiniLM-L6-v2` or `e5-small-v2` for embeddings, `cross-encoder/ms-marco-MiniLM-L-6-v2` for re-ranking, rule-based dispatcher and template SQL, an optional small Ollama model. Reason: CPU-only, free, reproducible.

## 7. Risks and mitigations

| Risk                                    | Mitigation                                                                                                   |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| Hallucinated maintenance procedure      | Extractive steps, per-claim grounding check, "No matching procedures found" fallback, 100% faithfulness test |
| Superseded guidance shown as current    | Metadata `status` and `superseded_by`, recency and authority stages, a test with a zero-tolerance target     |
| Wrong-aircraft applicability            | Serial/tail range join against `fleet`, explicit restriction lines                                           |
| Real AMM and fleet data unavailable     | Synthetic generator with ground-truth links, clearly labelled; optional public FAA data                      |
| Synthetic-data overfitting (too easy)   | Held-out templates and paraphrases for the test set, a few hand-written queries, honest failure analysis     |
| Unsafe or incorrect generated SQL       | Template fallback, read-only validator, table/column allow-list, row limits, unit tests                      |
| Stale cache entries                     | Cache key includes index version and tail, invalidation on any ingest, a stale-hit test                      |
| Laptop latency or RAM limits            | Small models, per-corpus indices, precomputed anomaly events, ONNX/quantised options, per-stage timing       |
| Misuse as a release or sign-off tool    | Request guardrail, persistent banner, A&P flags                                                              |
| Licence limits on manuals and bulletins | Download by script, do not commit proprietary material, check terms                                          |
| Over-claiming business value            | Label cost and time figures as illustrative assumptions and measure the baseline                             |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                                                                                                                                          |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| MVP   | A CPU-only laptop demo from one command shows a cited dossier from a messy squawk, supersession-safe answers, SQL plus document answers, guardrail refusals and a live scoreboard of gains (MRR@3, faithfulness, P95 <= 2 s, cache hits) over a flat-RAG baseline. |
| Full  | All experiments and ablations on the full synthetic and public corpus with 50+ queries, GraphRAG decision documented, human rubric, MRR >= 0.92, 100% faithfulness, ~40% cache hits and a documented failure analysis.                                             |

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

Use these specialist roles for Maintenance Oracle:

1. **PLAN_AGENT:** squawk/system parsing, applicability analysis, temporal/supersession review, dossier synthesis and maintenance-release guardrail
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

## Queue-based production decision: Maintenance Oracle

### Queue assessment

**Recommended production choice:** Kafka for sensor/HUMS and squawk event streams; RabbitMQ for document/index task jobs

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
    Work[Maintenance Oracle workload] --> Q1{Continuous high-volume event stream?}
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
