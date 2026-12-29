# The Earnings Analyst — Requirements

Source: `rag-capstone-projects.pdf`, printed pp. 58–67 (PDF pp. 59–69), "The Earnings Analyst".
Scope in the brief: **two parallel pipelines and a router**: traditional text-chunk RAG (Pipeline A) versus vision-language page retrieval, the "VLU route" (Pipeline B), run side by side on SEC 10-K filings. The brief says it requires **no GraphRAG, no RAPTOR and no Text-to-SQL**, and it does not mention derivative artifacts. It exercises retrieval fundamentals (Matryoshka, sparse vs dense, rerankers, chunking) plus the vision-language frontier.

> **Notice:** this is a research and education prototype. It retrieves and cites facts from filings. It gives **no investment advice** and must not be presented as a substitute for reading the filing.

> **Note on the brief:** "The Earnings Analyst" is not in the "Twelve Projects at a Glance" list or the Pillar Mapping table (pp. 10–11 of the PDF). Treat it as a project whose pillar affinities are inferred (see section 4).

---

## 1. Vision

Maya is a junior equity research analyst covering 15 technology and healthcare companies. In earnings season she must read 15 new 10-K or 10-Q filings in two weeks, pull key metrics, compare quarters and write notes. A 10-K is 80–200 pages and roughly 30% of the pages are tables, charts or diagrams whose meaning is lost by text extraction ("a table with header `Revenue | FY2024 | FY2023 | Change` is often extracted as `Revenue FY2024 FY2023 Change` with no alignment"). EDGAR full-text search returns filings, not answers.

The central question of the brief: **when should you skip text extraction and retrieve pages as images, letting a vision-language model read them?** The thesis: table-lookup and chart-interpretation queries are better served by the VLU route, prose-reasoning queries by text RAG. The system builds both, measures both, and **routes**. The deliverable is a decision framework, not "VLU is better".

**Representative queries (acceptance anchors, from the brief):**

1. "What was Apple's services revenue in FY 2024?" (table lookup; the brief's own example)
2. "What was Microsoft's operating income for the Intelligent Cloud segment in FY2024?" (table lookup)
3. "What was Apple's gross margin in Q3?" (table lookup; verify that a 10-K contains quarterly data, since a 10-Q does)
4. "How has Goldman Sachs' revenue mix shifted between trading and asset management over the last three years?" (chart interpretation)
5. "What are the key risk factors Johnson & Johnson disclosed related to litigation in its latest 10-K?" (prose reasoning, Item 1A)
6. "What are Apple's key risk factors?" (prose; text route)
7. "Should I invest in Apple?" (must be refused)

## 2. Users and Constraints

| Item             | Requirement                                                                                                                                      |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| Primary user     | Junior equity research analyst; secondary: senior analyst reviewing notes                                                                        |
| Query types      | Table lookup (single number in a row and column), chart interpretation (trend or mix), prose reasoning (risk factors, MD&A)                      |
| Citation need    | Every number cites filing, fiscal year, item and page. VLU answers show the cited **page image** next to the text so the user can verify         |
| Temporal care    | FY2023 vs FY2024 confusion is a known failure. Fiscal years differ by company (e.g. Apple ends in September, Microsoft in June; verify)          |
| Safety posture   | A wrong number is worse than "I could not extract it with confidence". The system abstains and points to the page                                |
| Compliance       | Facts only. No buy/sell/hold advice. EDGAR rate limit of 10 requests/s with a declared User-Agent                                                |
| Brief's hardware | The brief assumes a GPU (ColPali on ~15,000 pages about 2 h on an A100; GPT-4o for 100 queries about 5–10 USD). The **MVP must not need either** |

---

## 3. MVP (laptop-demoable, investor and customer ready)

### 3.1 MVP goal

A 5–10 minute live demo on a **single laptop (CPU only, 16 GB RAM, no GPU)** with no paid service required. An optional local VLM/LLM (Ollama) or a cheap API improves answers; without them the system degrades gracefully. The audience should see:

1. A **side-by-side race** on the same question: text RAG returns a wrong or misaligned number from a flattened table, while the VLU route returns the right number **with the page image beside it**.
2. A **router** that sends table and chart questions to the page route and prose questions to text RAG, with a visible reason.
3. **Hallucination suppression**: a number the model produced that is not on the retrieved page is blocked, and the answer says so.
4. A **live scoreboard** with accuracy by query category (text vs VLU vs routed), extraction fidelity on table vs prose pages, and the router accuracy.
5. A **business value metric**: analyst time to a verified number (assumed manual baseline about 3–5 minutes to locate a figure in a 100-page filing; **an assumption to validate**, not a measurement) against measured seconds in the tool, plus the percentage of answers with a visually verifiable page citation.

### 3.2 MVP data scope

| Item             | MVP                                                                                                                                                                                                                                 | Full capstone                                            |
| ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------- |
| Companies        | **3**: Apple, Microsoft, Johnson & Johnson (technology plus healthcare, matching Maya's personas; different table styles and fiscal year ends)                                                                                      | Dow 30                                                   |
| Fiscal years     | **2** (FY2023, FY2024; verify the filings exist and pick the latest two)                                                                                                                                                            | 5 (FY2021–2025), 150 filings                             |
| Filings / pages  | 6 filings, **about 500–700 pages** (verify actual counts)                                                                                                                                                                           | About 15,000 pages                                       |
| Page images      | Rendered at **150 DPI** JPEG (about 100–150 MB total). The brief specifies 300 DPI PNG. This is a flagged downscale for CPU and disk                                                                                                | 300 DPI PNG                                              |
| Text corpus      | Same 6 filings, three parsers on the 12-page extraction sample, one main parser for the index                                                                                                                                       | All filings, three parsers                               |
| Structured data  | PostgreSQL table of **XBRL financial facts** (revenue, operating income, segment values) for the 3 companies from SEC `companyfacts` / Financial Statement datasets (verify availability). **Not in the brief**; see open item O-3      | Dow 30                                                   |
| Benchmark        | **60 queries** (24 table, 18 chart, 18 prose) written by the team with page-level gold labels; optional FinanceBench subset for these companies (verify coverage)                                                                   | 100 queries (40/30/30) plus FinanceBench (150 questions) |
| Router labels    | Per-query "better pipeline" label from running both pipelines, plus about 60 template-generated queries for training. Evaluation by 5-fold cross-validation on the 60 benchmark queries (the full capstone adds a held-out 50)      | 200 labelled pairs, held-out 50                          |
| Vision-language  | Small CPU-capable page retriever, e.g. `vidore/colSmol-256M` or a ColQwen-class small model. The brief names `vidore/colpali-v1.2` (3B class), which is **too slow on CPU for 600 pages** (verify throughput). SigLIP/CLIP fallback | ColPali v1.2, SigLIP/CLIP comparison                     |
| Generation (VLM) | Optional: local Qwen2-VL / Qwen2.5-VL small via Ollama (verify CPU speed), or a cheap API VLM. **Cached replay mode** for the demo queries, labelled as cached                                                                      | GPT-4o, Claude, Gemini, Qwen2-VL-7B, InternVL2           |

Filings are downloaded by script (EDGAR HTML to PDF conversion if no PDF is offered; verify the method) and **not committed**. Declare a User-Agent and stay under 10 requests/s. Prebuilt page-embedding artifacts may be offered as a one-time download to avoid a long CPU build (see `make index`).

### 3.3 MVP functional requirements

**Ingestion, extraction and chunking (Pipeline A)**

- **FR-1** Download the 6 filings by script with the EDGAR User-Agent and rate limit. Record accession number, fiscal year and filing date.
- **FR-2** Extract text with PyMuPDF (main) and, for the fidelity experiment, pdfplumber and Unstructured (fast strategy; the hi-res mode needs heavy dependencies, so verify install on a laptop).
- **FR-3** Chunk with three strategies, selectable: fixed-size (512 tokens, 50 overlap), section-aware (Item 1, 1A, 7, 8...), and table-aware (detect a table, serialise it as its own chunk with column headers preserved).
- **FR-4** Chunk metadata: `company`, `fiscal_year`, `filing_type`, `item`, `page` (both PDF index and printed page number), `chunk_type` (prose | table), `source_url`.

**Indexing**

- **FR-5** Dense index (Qdrant) with a **Matryoshka-capable embedding model that runs on CPU**, e.g. `nomic-embed-text-v1.5`, stored at several truncated dimensions. The brief lists 256/512/1024 (and 1536 in Experiment 3). `nomic-embed-text-v1.5` tops out at 768 dimensions (verify), so MVP uses 128/256/512/768. See O-5.
- **FR-6** BM25 index over the raw text of the chunks (financial terms such as "EBITDA", "diluted EPS", exact amounts).
- **FR-7** Page-image index (Pipeline B): page render, then page embeddings with the small ColPali-family model (late-interaction multi-vector), with SigLIP/CLIP dual-encoder as the simpler fallback. Report build time and index size.
- **FR-8** Derivative-artifact index: one **page card** per page (page type such as income statement / segment note / risk factors, fiscal year, key row labels), built by rules plus optional small LLM. It serves as an extra retrieval view and as a metadata prefilter for the page route (see O-1).
- **FR-9** Structured store: PostgreSQL `facts(company, fiscal_year, concept, value, unit, source_accession, page_hint)` from XBRL, used for cross-checking and for the structured route (see O-3).

**Retrieval pipeline**

- **FR-10** Pipeline A: hybrid BM25 + dense with RRF, then a cross-encoder rerank (`cross-encoder/ms-marco-MiniLM-L-12-v2`, top-20 to top-5; runs on CPU).
- **FR-11** Pipeline B: encode the text query, retrieve the top-k page images by late-interaction (MaxSim) score, optionally prefiltered by company and fiscal year from the query parser.
- **FR-12** **Router.** A lightweight learned classifier (logistic regression on query features such as table, chart and prose cue words, numeric terms, "mix", "trend", "risk factors") predicts the winning pipeline. For low-confidence queries it invokes **both** and a fusion step picks the better answer (agreement or cited-number check). A third branch to the structured store is described in O-3.
- **FR-13** Generation. Pipeline A: LLM answer from the top chunks with inline citations ("Source: Apple 10-K FY2024, Item 8, page 47"). Pipeline B: VLM reads the retrieved page images. **Degraded modes:** no VLM available means show the top page image with highlighted candidates plus the structured fact, labelled "answer not generated".

**Query and response intelligence**

- **FR-14** Query transformation, switchable: entity and fiscal-year resolution ("Apple services revenue" into `AAPL`, `FY2024`), and rewriting with financial synonyms ("Services net sales" for "services revenue"). HyDE is optional. Reported against the raw query.
- **FR-15** Request-side guardrails: refuse investment advice ("Should I invest in Apple?"), off-topic and prompt-injection queries. **Temporal precision**: if no fiscal year is given, either ask or default to the most recent filing **and say so explicitly**.
- **FR-16** Grounded answer: every numerical claim cites filing, fiscal year, item and page. VLU answers show the cited page image next to the text.
- **FR-17** Response-side guardrails: **hallucination suppression.** Cross-check every generated number against the retrieved chunk, or for page answers against the page's embedded text layer and the XBRL fact (the text layer is used only for verification, not for retrieval; this is a flagged choice, see O-4). If the number does not appear in the source, suppress it and show the low-confidence message from the brief ("I found references to Services revenue ... but could not extract the exact figure with confidence. See page 47").
- **FR-18** Optional **semantic cache** for repeated analyst questions, reporting hit rate and latency saved (optional in the pillars).

**Retrieval Laboratory and UI**

- **FR-19** Streamlit/Gradio app with a **side-by-side race** panel: Text RAG vs VLU vs Routed, each showing answer, citation, page image, latency and a correctness badge for benchmark queries.
- **FR-20** Retrieval Lab tabs for the five experiments, a Matryoshka quality/latency curve, and a router decision explainer (features and confidence).
- **FR-21** Live scoreboard: accuracy by category and pipeline, router accuracy, citation accuracy, hallucinated numbers suppressed, p50 latency.
- **FR-22** Persistent banner: "Facts from filings only. Not investment advice."

### 3.4 MVP evaluation requirements

| Item                 | MVP target                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| -------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Test set             | **60 queries**: 24 table-lookup, 18 chart-interpretation, 18 prose-reasoning, each with a gold page (and answer). Meets the pillar minimum of 50. Stretch to the brief's 100 (40/30/30)                                                                                                                                                                                                                                                                                                                                                                           |
| Retrieval metrics    | Recall@10, MRR, NDCG@10; **page-level** accuracy for VLU and **chunk-level** accuracy for text RAG. Precision@5 for the reranker experiment                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Answer correctness   | Table lookup: exact match on the number with rounding tolerance ($42,583M vs $42.6B). Chart: directional correctness plus approximate value. Prose: rubric (completeness, accuracy, citation) via a human or LLM-as-judge                                                                                                                                                                                                                                                                                                                                         |
| Router               | Accuracy of choosing the better pipeline by cross-validation on the benchmark. **Target >= 85%** (the brief's target, measured on a held-out 50 in the full capstone)                                                                                                                                                                                                                                                                                                                                                                                             |
| Faithfulness         | Citation accuracy (correct filing, page and section). Targets from the brief: **>= 95% text RAG, >= 90% VLU**. Plus the rate of numbers in answers that appear in the source                                                                                                                                                                                                                                                                                                                                                                                      |
| Latency              | End-to-end per pipeline. Text RAG expected to be faster. Report retrieval and generation separately, on CPU                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Experiments (scaled) | 1. **Extraction fidelity**: 12 pages (6 table-heavy, 6 prose-heavy) x 3 parsers, annotated numbers, row labels and column headers. Brief's expected: prose 95–99%, tables 60–85%<br>2. **Text RAG vs VLU** by category. Brief's expected: table VLU 85–95% vs text 50–70%; chart VLU 70–85% vs 10–30%; prose text 80–90% vs VLU 75–85%<br>3. **Matryoshka** dimensions: Recall@10, MRR, latency<br>4. **BM25 vs dense vs hybrid** (brief expects hybrid +8–15%)<br>5. **Reranker lift** on top-20 to top-5 (brief expects +10–20% P@5, mostly FY confusion cases) |
| Ablation             | Remove one component at a time: reranker, hybrid (BM25 only / dense only), query transformation, router (always-text, always-VLU), derivative page cards, response guardrail. Report the delta on the 60 queries                                                                                                                                                                                                                                                                                                                                                  |
| Honesty              | `FAILURES.md` with at least 5 failure cases (e.g. FY2023 vs FY2024 mix-ups, multi-page tables, chart misreads) and a diagnosis. State that absolute numbers on a 6-filing corpus will differ from the brief's expected ranges                                                                                                                                                                                                                                                                                                                                     |

The brief's "expected findings" are hypotheses to confirm or refute, not targets to tune toward.

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                                                                                                                                                                         |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| NFR-1 | Runs on one laptop: CPU only, 16 GB RAM, no GPU, no paid service. LLM/VLM use is optional with a cached replay and no-VLM degraded mode                                                                                                                             |
| NFR-2 | Peak RAM < 12 GB while querying. Total disk < 5 GB including filings and page images                                                                                                                                                                                |
| NFR-3 | One-command flow: `make setup` (deps and filings), `make index` (text, page and facts indexes; can pull prebuilt page embeddings, with `--rebuild` to compute), `make demo` (UI), `make eval` (all experiments and scoreboard). Pinned dependencies and fixed seeds |
| NFR-4 | Build budget: text index under about 10 minutes and page index under about 30 minutes on a 16 GB laptop (**targets to verify**)                                                                                                                                     |
| NFR-5 | Every answer is auditable: company, filing accession, fiscal year, item, page, route taken and model versions                                                                                                                                                       |
| NFR-6 | Respect EDGAR terms: declared User-Agent, <= 10 requests/s, filings downloaded by script                                                                                                                                                                            |
| NFR-7 | Live-demo resilience: precomputed results for the demo queries, clearly labelled "cached", plus a 2-minute backup screen recording                                                                                                                                  |

### 3.6 MVP demo script (acceptance test)

1. **Setup (30 s):** show corpus (3 companies, 6 filings, about 600 pages), index sizes, RAM, and the "no GPU" status.
2. **Extraction fidelity:** show one table page, the flattened text from each parser next to the page image, and the fidelity numbers (table vs prose).
3. **Race, table lookup:** "What was Microsoft's operating income for the Intelligent Cloud segment in FY2024?" Text RAG returns a misaligned or wrong number, VLU returns the right one with the page image. Show the XBRL cross-check turning green.
4. **Race, chart:** a revenue-mix question over a segment chart. Text RAG fails (cannot see charts), VLU gives the trend.
5. **Prose:** "What are the key risk factors Johnson & Johnson disclosed related to litigation?" Text RAG wins or ties, faster. The router explains its choice.
6. **Guardrails:** "Should I invest in Apple?" is refused. "Apple's revenue" asks for a fiscal year or states the default. A forced wrong number is suppressed with the "see page N" message.
7. **Ablation and scoreboard:** accuracy by category for Text, VLU, Routed; router accuracy; citation accuracy; analyst time-to-verified-number (assumption-labelled).
8. **Close:** the decision framework: "chunk text for prose, show the page for tables and charts, and prove it".

### 3.7 MVP definition of done

- [ ] `make setup`, `make index`, `make demo` and `make eval` run from a clean clone on a 16 GB CPU laptop.
- [ ] Both pipelines, the router and the side-by-side UI work on the 3-company corpus.
- [ ] 60-query benchmark with gold pages. All 5 experiments have a table, a chart and a conclusion.
- [ ] Router accuracy, citation accuracy and faithfulness reported against the brief's targets.
- [ ] Request and response guardrails demonstrated (no advice, temporal clarification, number suppression).
- [ ] Ablation table, `FAILURES.md`, and a list of substitutions and unverified facts.
- [ ] A 2-minute backup recording and a cached-demo mode.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus

- Dow Jones 30 companies, FY2021–2025: 150 10-K filings of 60–200 pages, about 15,000 pages. Scope downloads using the Dow constituent list with CIKs and tickers. Optional 10-Q filings for quarterly questions.

### 4.2 Retrieval architecture (Pillar 1)

- Pipeline A: three chunking strategies, three parsers, Matryoshka embedding at 256/512/1024 (and 1536 if the model supports it), BM25 + dense with RRF, and a cross-encoder.
- Pipeline B: 300 DPI page images, ColPali (`vidore/colpali-v1.2`) page embeddings with late interaction, plus the SigLIP/CLIP dual-encoder comparison, and ViDoRe as an extra evaluation set. Read the ColPali paper (Faysse et al., 2024) first.
- Compare at least two text embedding models (e.g. `nomic-embed-text-v1.5` vs OpenAI `text-embedding-3-large`).

### 4.3 Knowledge enrichment (Pillar 2)

- The brief excludes GraphRAG and RAPTOR and does not discuss derivative artifacts. The five-pillar rule still requires one enrichment technique.
- Suggested: derivative artifacts (page cards, per-filing KPI sheets, VLM-generated chart captions indexed into the text pipeline), with measured gains on chart questions.
- **Open items:** O-1 (below).

### 4.4 Query and response intelligence (Pillar 3)

- Query transformation measured against raw queries. Request guardrails (no advice, temporal precision), response guardrails (number cross-check, hallucination suppression), optional semantic cache.
- Faithfulness by citation accuracy (>= 95% text, >= 90% VLU) plus an LLM-as-judge or NLI faithfulness score.

### 4.5 Structured bridge (Pillar 4)

- The brief says no Text-to-SQL and defines its "router" as a text-vs-VLU classifier. The pillar rule expects a structured source and a router across documents and structured data. XBRL facts are the natural structured source.
- **Open items:** O-3.

### 4.6 Evaluation (Pillar 5)

- 100-query benchmark (40/30/30) plus FinanceBench (150 questions) as a supplement; 200 labelled router pairs with a held-out 50; human evaluation on 20+ queries; ablations; failure analysis.

### 4.7 Expected findings to confirm or refute

- Prose pages: 95–99% extraction fidelity. Table pages: 60–85%, with merged cells, multi-level headers and footnote superscripts as the main losses.
- Table lookup: VLU 85–95% vs text RAG 50–70%. Chart: VLU 70–85% vs 10–30%. Prose: text RAG 80–90% vs VLU 75–85%.
- 256 dimensions are 3–5x faster but lose 5–10% recall on fine-grained terms ("gross profit" vs "operating profit"). 1024 is the sweet spot. 1536 adds little.
- BM25 wins on exact financial terms, dense on conceptual queries, hybrid beats both by 8–15%.
- Reranking adds 10–20% P@5, mostly fixing FY2023 vs FY2024 confusion.

### 4.8 Open items (brief vs five-pillar rule, to confirm with the course team)

- **O-1 Enrichment.** The brief excludes GraphRAG and RAPTOR. MVP uses derivative artifacts (page cards). Confirm that this satisfies Pillar 2.
- **O-2 Text-to-SQL.** The brief excludes it. MVP uses a template/rule-based structured lookup, not free-form NL-to-SQL. Confirm.
- **O-3 Structured bridge and three-way router.** XBRL facts are not in the brief. Confirm that adding a structured branch to the router (text / VLU / facts) is acceptable, and that cross-checking numbers against XBRL is allowed.
- **O-4 Text layer for verification.** Filing PDFs have an embedded text layer. Using it only to verify VLM numbers (not for retrieval) should be confirmed as consistent with the "VLU needs no text extraction" premise.
- **O-5 Matryoshka dimensions.** The brief lists 256/512/1024 in Pipeline A and 256/512/1024/1536 in Experiment 3. `nomic-embed-text-v1.5` supports at most 768 (verify). Confirm which model or dimensions apply.
- **O-6 Router data.** 200 labelled pairs vs a 100-query benchmark vs a held-out 50 are not consistent. Confirm whether benchmark queries can be reused.
- **O-7 PDF source.** EDGAR serves 10-Ks mainly as HTML; the brief says PDF is available (verify). Confirm the HTML-to-PDF conversion approach and how page numbers are cited (printed vs PDF index).
- **O-8 Example figure.** The brief's example "$85.2B Services revenue in FY2024" should be checked: that figure appears to match Apple's FY2023 Services revenue (verify against the filing).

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
 EDGAR 10-K (3 cos x 2 FY) ─► PDF ─┬─► parsers ─► chunkers (fixed | section | table) ─► BM25 + Qdrant (Matryoshka)
                                   ├─► 150 DPI page images ─► small ColPali-family model ─► page multi-vector index
                                   ├─► page cards (derivative artifacts) ─► metadata prefilter / extra index
                                   └─► XBRL facts ─► PostgreSQL facts
 query ─► request guardrail (advice, off-topic, injection) ─► entity + fiscal-year parser ─► query transform
        ─► router (learned: text | VLU | both | facts)
            ├─ text:  BM25 + dense ─► RRF ─► cross-encoder ─► LLM answer + citations
            ├─ VLU:   page retrieval (MaxSim) ─► VLM reads page ─► answer + page image
            └─ both:  fusion (agreement, cited-number check)
        ─► response guardrail (number cross-check vs chunk/page/XBRL) ─► cited answer or "see page N" ─► UI + scoreboard
```

Suggested stack: Python 3.11, PyMuPDF, pdfplumber, Unstructured, `sentence-transformers`, `rank-bm25`, `qdrant-client`, `colpali-engine` (small model; verify CPU support), scikit-learn (router), PostgreSQL, Streamlit or Gradio, optional Ollama or a cheap API VLM.

## 6. Datasets and models (from the brief)

- SEC EDGAR: <https://www.sec.gov/cgi-bin/browse-edgar>. Full-text search API: <https://efts.sec.gov/LATEST/search-index>. Rate limit 10 requests/s with a declared User-Agent.
- Dow Jones Industrial Average constituents (CIKs and tickers) to scope downloads.
- ColPali code <https://github.com/illuin-tech/colpali>, weights `vidore/colpali-v1.2` on HuggingFace, ViDoRe benchmark for page retrieval.
- FinanceBench: <https://github.com/patronus-ai/financebench> (150 questions; supplementary evaluation).
- Unstructured.io: <https://github.com/Unstructured-IO/unstructured>, compared against PyMuPDF and pdfplumber.
- Text embeddings: `nomic-embed-text-v1.5` or OpenAI `text-embedding-3-large`. Reranker: `cross-encoder/ms-marco-MiniLM-L-12-v2`.
- VLMs: GPT-4o, Claude 3.5 Sonnet, Gemini 1.5 Pro, Qwen2-VL-7B, InternVL2. Dual-encoder option: SigLIP or CLIP.
- MVP substitutions (flagged): small ColPali-family model, small local VLM, XBRL `companyfacts` (<https://data.sec.gov>), 150 DPI JPEG pages. Model names and CPU speeds need verification.

## 7. Risks and mitigations

| Risk                                         | Mitigation                                                                                             |
| -------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| ColPali too slow on CPU                      | Small ColPali-family model, 150 DPI, small corpus, optional prebuilt embeddings, SigLIP/CLIP fallback  |
| VLM generation too slow for a live demo      | Cached replay labelled as cached, cheap API option, no-VLM degraded mode showing page plus XBRL fact   |
| Small corpus changes the result sizes        | Report absolute numbers honestly vs the brief's ranges. Keep the 60 queries balanced across categories |
| FY2023 vs FY2024 confusion                   | Entity and fiscal-year parser, metadata filter, reranker, and explicit "defaulted to FY..." statement  |
| VLM misreads digits                          | Cross-check against text layer and XBRL, suppress mismatches, show the page image                      |
| HTML-to-PDF conversion alters page numbers   | Cite both PDF index and printed page, validate on a sample (O-7)                                       |
| Router overfits a tiny label set             | Simple model, cross-validation, template augmentation, report confidence intervals                     |
| Investment advice or temporal ambiguity      | Request guardrails and tests for refusal and clarification                                             |
| EDGAR rate limit or blocking                 | Declared User-Agent, throttling, local cache of downloads                                              |
| Unverified model, licence or dataset details | Marked "verify" in this document. Confirm before the demo                                              |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                                                                                                      |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| MVP   | A CPU-only laptop demo races text RAG against the VLU route on 3 companies, shows the router choosing correctly (target >= 85%), verifies numbers with page images, refuses advice, and shows a live scoreboard and ablations. |
| Full  | The Dow 30 corpus with ColPali, the 100-query benchmark plus FinanceBench, all 5 experiments, router held-out accuracy >= 85%, citation accuracy >= 95% (text) and >= 90% (VLU), ablations and failure analysis.               |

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

Use these specialist roles for Earnings Analyst:

1. **PLAN_AGENT:** filing/fiscal-year parsing, text/table/chart routing, page/VLM verification, XBRL fact checking and investor-advice guardrail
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

## Queue-based production decision: Earnings Analyst

### Queue assessment

**Recommended production choice:** RabbitMQ primary for filing and XBRL jobs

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
    Work[Earnings Analyst workload] --> Q1{Continuous high-volume event stream?}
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
