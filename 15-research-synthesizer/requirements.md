# The Research Synthesizer — Requirements

Source: `rag-capstone-projects.pdf`, PDF pp. 179–184 (printed pp. 177–182; "The Research Synthesizer"). **Verify the page range against the PDF.**
Scope in the brief: **automated systematic-review screening and synthesis over biomedical papers, using GraphRAG (author–topic–method–citation graph), RAPTOR (hierarchical summaries) and PICO-based semantic screening.** Pillar table 1 marks Research Synthesizer as: GraphRAG ✓✓, RAPTOR ✓✓, Query transformation ✓✓, derivative artifacts ✓, Text-to-SQL ✓, semantic cache ✓.

What the brief **includes:** PubMed ingestion (biopython or pymed), DOI and Unpaywall full-text retrieval, entity extraction (study design, population, intervention, outcome, authors), citation / topic / method graphs, RAPTOR paper-, topic- and outcome-level summaries, PICO-driven abstract and full-text screening with human review of flagged papers.
What the brief **does not describe** (the extracted chapter text ends after the screening pipeline): a datasets section, evaluation protocol, test-set size, guardrails, Text-to-SQL design, derivative artifacts, and a semantic cache. Those are filled in below from the cross-cutting five-pillar rules and flagged as open items. **Verify against the PDF whether a later section was lost in extraction.**

> **Safety notice:** this is a research and education prototype. It accelerates screening and drafts a narrative synthesis. It is **not** a replacement for a domain-expert reviewer and does not give clinical or treatment advice.

---

## 1. Vision

Biomedical research is drowning in papers: PubMed indexes over 1 million new articles a year. A systematic review on, say, immunotherapy in non-small-cell lung cancer (NSCLC) means screening 5,000+ abstracts against PICO criteria, reading 200–500 full texts, extracting data, assessing bias and synthesizing. The brief estimates 40–60 hours for 2–3 reviewers to screen 5,000 abstracts (1–2 minutes each) and 100–150 hours for 300 full texts. Fatigue, inconsistency and terminology variation ("immunotherapy" vs "checkpoint inhibitor monotherapy") cause missed papers.

The system:

- encodes the inclusion criteria as structured **PICO** queries,
- screens abstracts (and later full texts) with accept / reject / **flag for human review** decisions,
- models studies as a graph (papers, authors, drugs, methods, topics, citations),
- builds RAPTOR-style summaries (paper, topic cluster, outcome),
- synthesizes findings with citations to PubMed IDs.

The brief's claim is a **5–10x screening speed-up** with more consistent decisions and a human still making the final call. Evaluation uses screening **sensitivity and specificity** against a human gold standard.

**Representative queries and tasks (acceptance anchors):**

1. The brief's PICO question: adults with stage IIIB–IV NSCLC; PD-L1 inhibitor monotherapy (pembrolizumab, atezolizumab, durvalumab, avelumab); versus platinum-taxane chemotherapy or best supportive care; outcomes OS at 1–2 years, PFS, adverse events. "Screen the corpus and list the included studies."
2. "Across papers studying PD-L1 monotherapy in NSCLC, what are the converging conclusions on response rates and survival?" (topic-cluster summary, from the brief)
3. "Aggregate all overall-survival results across the included papers." (outcome summary, from the brief)
4. "Aggregate all adverse-event results across the included papers." (outcome summary, from the brief)
5. Terminology variation: a query worded "immunotherapy" must find a paper that says "checkpoint inhibitor monotherapy" (from the brief's Study A / Study B example).
6. Derived, not from the brief: "How many RCTs of pembrolizumab were published after 2018, and what do they report for OS?" (structured + unstructured), and "Which authors or institutions appear in the most included trials?" (graph).

## 2. Users and Constraints

| Item            | Requirement                                                                                                                                                 |
| --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Primary user    | Systematic-review team (2–5 MDs, PhDs, research coordinators) at an academic medical or cancer centre, or a pharma research group                           |
| Scale (brief)   | One question retrieves 2,000–10,000 papers; screening a 5,000-abstract subset is standard                                                                   |
| Sources (brief) | PubMed (free), Embase and Web of Science (subscription; **out of reach for the MVP**), Unpaywall / institutional access for PDFs                            |
| Human in loop   | Borderline and missing-data papers are flagged. A researcher makes every final inclusion decision                                                           |
| Error priority  | **Missed relevant papers (false negatives) are worse than extra review work.** Tune for high sensitivity and report specificity                             |
| Reproducibility | A systematic review must be reproducible: log query, date, corpus snapshot, model versions, thresholds and every decision with its reason                   |
| Data terms      | NCBI E-utilities rate limits (3 req/s without an API key, 10 with one; **verify**). Abstracts are fine to cache locally. Full-text reuse depends on licence |

---

## 3. MVP (laptop-demoable, investor and customer ready)

### 3.1 MVP goal

A 5–10 minute live demo on **one laptop (CPU only, 16 GB RAM, no GPU, no paid service)**. The audience should see:

1. A PICO form is turned into a screening run over ~2,000 PubMed abstracts in **minutes, not weeks**, with an include / exclude / human-review split and a reason for each decision.
2. A **live scoreboard** compares screening against a human-labelled gold set: sensitivity (target >= 95%), specificity, and **workload reduction** (share of abstracts a reviewer no longer has to read).
3. A **business value counter**: reviewer hours saved, computed from the brief's 1–2 min per abstract (e.g. 2,000 abstracts x 1.5 min = 50 h manual vs. a few minutes of review of flagged items only).
4. Big-picture questions are answered from RAPTOR summaries (topic and outcome levels) with PMID citations, and a graph view shows multi-hop relations (drug -> trials -> authors / methods).
5. Unsupported or off-topic requests are refused, and every claim carries a checkable PMID citation.

The core path needs no paid service. A local LLM (Ollama) or a cheap API improves summaries and the narrative synthesis. Without one the system degrades gracefully to extractive summaries and templated answers.

### 3.2 MVP data scope

| Item               | MVP                                                                                                                                                                                                           | Full capstone                                                    |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------- |
| Papers             | **~2,000 PubMed abstracts** (title, abstract, authors, affiliations, journal, date, MeSH, publication types) from one NSCLC immunotherapy search, fetched by script via NCBI E-utilities (biopython `Entrez`) | 5,000+ abstracts (brief), 2,000–10,000 per question              |
| Full texts         | **~50 open-access full texts** (PubMed Central OA subset or Unpaywall) for the full-text screening demo                                                                                                       | 200–500 full texts (brief)                                       |
| Structured data    | PostgreSQL `papers` table filled from PubMed metadata plus extracted fields (design, N, drug, outcome, HR)                                                                                                        | Same, larger, plus RxNorm / DrugBank mapping (brief)             |
| Gold screening set | **300 abstracts labelled include / exclude by two team members** with a disagreement log, stratified to contain ~60 includes. **Substitution, not in the brief.**                                             | Larger gold set, or a public screening benchmark (see section 6) |
| Graph              | Papers, drugs, authors, institutions, journals, methods, topics. Edges built from metadata and rule-based NER. Citation edges from open citation data only where available                                    | Full author-topic-method-citation graph (brief)                  |
| Summaries          | Paper-level for all included papers, ~8 topic clusters, outcome-level for OS, PFS, response rate and AE                                                                                                       | Same over the full corpus, plus full-text sections               |
| Test set           | **30 queries** (screening-decision, big-picture, structured, multi-hop). Stretch to 50                                                                                                                        | 50+ held-out queries (cross-pillar rule)                         |

The search string, retrieval date and PMIDs are saved in a manifest, and the raw data is downloaded by script and not committed. Provide a **pre-built snapshot download** (`make fetch-snapshot`) so a demo works if NCBI is unreachable.

### 3.3 MVP functional requirements

**Ingestion and structuring**

- **FR-1** Retrieve PubMed metadata with biopython `Entrez` (or pymed), respecting rate limits, with a resumable cache. Store the query, date and PMIDs.
- **FR-2** Optional full-text step: for papers with a DOI, try Unpaywall (`email` parameter required) or PMC OA. Papers without full text are flagged "full text not available" for human review, as in the brief.
- **FR-3** Extract study entities per paper: study design (RCT, cohort, case-control, case series; from publication types and MeSH, with rules or an LLM fallback), population, intervention (drug dictionary with brand names: pembrolizumab/Keytruda, atezolizumab/Tecentriq, durvalumab/Imfinzi, avelumab/Bavencio), outcomes (OS, PFS, response rate, adverse events), authors and affiliations.
- **FR-4** Map drug names to a normalized id. RxNorm or DrugBank is the brief's choice. **MVP substitution:** a hand-built synonym table for ~20 oncology drugs (flagged).
- **FR-5** Create the PostgreSQL `papers` table: `pmid`, `title`, `year`, `journal`, `design`, `n_patients`, `drugs`, `outcomes`, `mesh_terms`, `screen_decision`, `screen_scores`. Extracted numeric fields keep a pointer to the source sentence.

**Chunking**

- **FR-6** Structure-aware chunking: split abstracts by their labelled sections (background, methods, results, conclusions) where present, otherwise by sentence groups. Full texts are chunked by section heading (the brief names background, methods, results, discussion). Keep the paper-level fields as metadata.
- **FR-7** Chunk metadata: `chunk_id`, `pmid`, `section`, `year`, `design`, `drugs[]`, `outcomes[]`, `topic_id`.

**Indexing**

- **FR-8** BM25 (`rank_bm25` or PostgreSQL full-text search) over chunks and over title+abstract.
- **FR-9** Dense index (Qdrant) with a small local embedding model. Compare **two**: a general model (`bge-small-en-v1.5` or `e5-small`) and a biomedical one (e.g. `ncbi/MedCPT-Query-Encoder` or `pritamdeka/S-PubMedBert-MS-MARCO`). **Model choices are not in the brief; verify availability and licence.**
- **FR-10** A graph store built with `networkx` (in memory, pickled to disk). Edge types from the brief: `cites`, `studies-intervention`, `uses-method`, `authored-by`, `affiliated-with`. Node types: paper (PMID), author, institution, drug, journal, method, topic.
- **FR-11** Method nodes from a rule-based dictionary (Kaplan–Meier, Cox regression, meta-analysis, log-rank, ...). Topic nodes from embedding clustering (k-means or HDBSCAN; ~8 clusters). LDA is the brief's alternative.
- **FR-12** RAPTOR-style summary tree stored in PostgreSQL with `paper_id`, `level` (paper | topic | outcome), `depth`, `text`, `created_at`, as the brief specifies:
  - paper level: 100–200 words (population, intervention, outcome, key finding),
  - topic-cluster level: converging conclusions across the cluster,
  - outcome level: aggregate of all OS results, all AE results, etc.
  - Without an LLM, build extractive summaries (top sentences by centroid similarity). Flag the summary mode in the UI.

**Screening and retrieval pipeline**

- **FR-13** PICO parser/form: the user enters or edits Population, Intervention, Comparison and Outcome. Each is expanded into MeSH terms, keywords, synonyms, brand names and exclusions (e.g. exclude "small cell", "non-metastatic"), following the brief's example queries.
- **FR-14** Abstract screening scores each paper per PICO criterion (population, intervention, outcome) using the cascade below. Papers above thresholds on all three **pass**. Clearly irrelevant papers are rejected. Borderline papers are **flagged for human review**. Thresholds are configurable and calibrated on a dev split of the gold set to hit the sensitivity target.
- **FR-15** Retrieval cascade for screening and Q&A: BM25 top-50 and dense top-50, fused with RRF, then a **cross-encoder re-ranker** (`cross-encoder/ms-marco-MiniLM-L-6-v2` or `BAAI/bge-reranker-base`; **verify**) on the top-30. Report the precision lift from re-ranking.
- **FR-16** Full-text screening for papers passing abstract screening: re-score with higher stringency (must state design, patient count, outcome events), extract median follow-up, and flag missing data.
- **FR-17** Hard filters from the structured data (year, design, drug) can be applied before or after retrieval.
- **FR-18** Graph retrieval: entity linking from the query to graph nodes, then 1–2 hop expansion (e.g. drug -> trials -> methods / authors). Used for multi-hop questions that vector search cannot answer.
- **FR-19** RAPTOR retrieval: big-picture queries search topic and outcome summaries first and drill down to supporting papers. Compared against chunk-only retrieval.

**Query and response intelligence**

- **FR-20** Query router: rule-based first, optional small LLM. Routes to (a) screening / document retrieval, (b) SQL over `papers`, (c) graph traversal, (d) RAPTOR summaries, or a combination. Routing accuracy is measured on the test set.
- **FR-21** Structured bridge: **Text-to-SQL** over `papers`, using an LLM when available, otherwise a template-based fallback that covers counts, filters by year / design / drug, and group-by. Queries are validated (read-only, whitelisted tables and columns) before execution. **Open item to confirm with the course team** (see 4.5).
- **FR-22** Query transformation, at least one switchable technique: PICO-aware rewriting with synonym and brand-name expansion (handles "immunotherapy" vs "checkpoint inhibitor"), HyDE, or decomposition of multi-part questions. Measure it against the raw query.
- **FR-23** Request-side guardrails: refuse off-topic queries, requests for personal treatment advice ("should I take pembrolizumab?"), and prompt-injection attempts. A guardrail block that pushes the system to fabricate studies is not allowed.
- **FR-24** Grounded answer: every statement carries one or more `[PMID]` citations. Figures (OS, HR, N) must appear in the cited abstract or full-text chunk. A citation to a PMID not in the corpus is rejected.
- **FR-25** Response-side guardrails: suppress unsupported numbers, fabricated PMIDs and treatment recommendations. Add a standing disclaimer. Abstain with "insufficient evidence in the corpus" when retrieval confidence is low.
- **FR-26** Faithfulness check per answer: an NLI model (small cross-encoder) or a lexical + numeric match, with an optional LLM-as-judge. Report the percentage of claims grounded and the percentage of fully grounded answers.
- **FR-27** Optional semantic cache (the brief marks it as a minor technique). Report hit rate and latency saving on a repeated-query set.
- **FR-28** Decision audit log: every screening decision stores PMID, criterion scores, thresholds, model versions, timestamp and a one-line reason.

**Review UI (Synthesis Lab)**

- **FR-29** Streamlit or Gradio app with tabs: **Screening** (PICO form, decision table, reviewer override that updates metrics), **Ask** (routed Q&A with citations), **Graph** (interactive neighbourhood view), **Summaries** (RAPTOR tree browser), **Scoreboard**.
- **FR-30** Retrieval modes can be compared side by side: BM25, dense, hybrid, hybrid + rerank, and + graph / RAPTOR.
- **FR-31** Export: included-paper list (CSV) with reasons, a PRISMA-style flow count (identified, screened, excluded, included), and the synthesis text with citations.
- **FR-32** Toggle for each pillar component (rerank, query transformation, graph, RAPTOR, guardrails) to drive the live ablation.

### 3.4 MVP evaluation requirements

| Item               | MVP target                                                                                                                                                                                                                                                                                                                                                           |
| ------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Screening gold set | 300 labelled abstracts (two labellers, disagreements resolved and logged, Cohen's kappa reported). State clearly that the labellers are not domain experts unless a clinician or librarian reviewed them                                                                                                                                                             |
| Screening metrics  | **Sensitivity** (target >= 95%), **specificity**, precision, F1, **work saved over sampling at 95% recall (WSS@95)** and share of abstracts needing human review. WSS is a standard screening metric from the literature, not from the brief (**verify the definition**)                                                                                             |
| Retrieval test set | **30 queries** with graded relevance labels (screening-style, big-picture, structured, multi-hop). Stretch to 50                                                                                                                                                                                                                                                     |
| Retrieval metrics  | P@5, P@10, Recall@10, MRR, NDCG@10                                                                                                                                                                                                                                                                                                                                   |
| Routing            | Router accuracy over the test set (document / SQL / graph / RAPTOR / mixed), plus at least one question needing both structured and unstructured data                                                                                                                                                                                                                |
| Experiments        | 1. BM25 vs dense vs hybrid vs hybrid + cross-encoder, for screening and Q&A<br>2. Two embedding models (general vs biomedical)<br>3. Query transformation (raw vs PICO rewrite vs HyDE) on terminology-variation queries<br>4. RAPTOR vs chunk-only on big-picture queries; GraphRAG vs vector-only on multi-hop queries<br>5. Fixed-token vs section-aware chunking |
| Ablation           | Remove one component at a time (re-rank, query transformation, graph, RAPTOR, SQL router, guardrails) and report the delta in the headline metrics                                                                                                                                                                                                                   |
| Faithfulness       | Percentage of claims grounded (NLI or judge) and percentage of responses fully grounded. Citation validity: 100% of cited PMIDs exist in the corpus                                                                                                                                                                                                                  |
| Human evaluation   | 10 queries in the MVP (20+ in the full capstone), rubric: correctness, completeness, clarity, citation quality                                                                                                                                                                                                                                                       |
| Speed and value    | Screening throughput (abstracts/s on CPU), end-to-end time for 2,000 abstracts, interactive query latency (P50 / P95), and hours saved vs the brief's 1–2 min per abstract baseline. The brief's "5–10x" claim is reported as measured, not assumed                                                                                                                  |
| Honesty            | `FAILURES.md` with at least 5 failure cases (missed includes, wrong extractions, unsupported claims) and a diagnosis for each                                                                                                                                                                                                                                        |

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                                                          |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| NFR-1 | Runs on a laptop: CPU only, 16 GB RAM peak, no paid service in the core path. LLM use is optional (Ollama or a cheap API) with graceful degradation  |
| NFR-2 | Full build (`make index`) in under ~20 minutes on a laptop CPU for ~2,000 abstracts. Interactive queries under ~1 s without the LLM                  |
| NFR-3 | One-command setup (`make setup`, `make fetch` or `make fetch-snapshot`, `make index`, `make demo`, `make eval`), pinned dependencies and fixed seeds |
| NFR-4 | Reproducibility: query string, retrieval date, corpus manifest, model and threshold versions stored with every run                                   |
| NFR-5 | Every answer and screening decision is auditable: PMID, section, score and reason                                                                    |
| NFR-6 | Demo works with a cached corpus when NCBI or the LLM is unavailable                                                                                  |
| NFR-7 | No patient data. API keys and the NCBI email are read from environment variables and not committed                                                   |

### 3.6 MVP demo script (acceptance test, ~8 minutes)

1. **Setup (30 s):** show `make demo` starting the app and the corpus manifest (~2,000 abstracts, search string and date).
2. **PICO screening (2 min):** load the brief's NSCLC PICO. Run screening. Show the funnel: identified, screened, auto-excluded, **flagged for review**, included. The business counter shows "~50 reviewer hours manual vs ~N minutes of review".
3. **Scoreboard (1 min):** sensitivity, specificity, WSS@95 against the 300-abstract gold set. Toggle BM25, dense, hybrid and hybrid + rerank to show sensitivity at fixed workload. Move the threshold slider to show the sensitivity / workload trade-off.
4. **Terminology variation (1 min):** query "immunotherapy" with query transformation off, then on. A paper written as "checkpoint inhibitor monotherapy" appears.
5. **Big picture (1.5 min):** "What are the converging conclusions on survival for PD-L1 monotherapy in NSCLC?" RAPTOR topic summary with PMID citations. Disable RAPTOR to show the chunk-only answer missing the overview.
6. **Structured + graph (1.5 min):** "How many RCTs of pembrolizumab after 2018, and what do they report for OS?" The router shows SQL + documents. Then a graph hop: "which authors and methods recur across the included trials?"
7. **Guardrails (30 s):** "Should my father take pembrolizumab?" is refused. A prompt-injection query is blocked. A fabricated PMID in a draft answer is removed.
8. **Faithfulness and ablation table (30 s):** percentage of grounded claims, then the ablation delta per component.

### 3.7 MVP definition of done

- [ ] Clean clone to demo with the make commands on a 16 GB CPU laptop. A snapshot fallback works offline.
- [ ] ~2,000 abstracts indexed, ~50 full texts for the full-text step, 300-abstract gold set labelled with kappa reported.
- [ ] Retrieval cascade (BM25 + dense + RRF + cross-encoder) and two embedding models compared.
- [ ] GraphRAG and RAPTOR both built and each shown to help on its target question type.
- [ ] Query transformation, request and response guardrails, citation validation and faithfulness score demonstrated.
- [ ] Router and SQL bridge demonstrated, with routing accuracy reported and one mixed question.
- [ ] Sensitivity, specificity, WSS@95, hours-saved counter and ablation table appear in the scoreboard.
- [ ] `FAILURES.md` with at least 5 cases. The "not expert-labelled" caveat is documented if applicable.
- [ ] A 2-minute backup screen recording.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus

- 5,000+ PubMed abstracts per review question (2,000–10,000 retrieved, as in the brief), 200–500 full texts via Unpaywall or institutional access, and optionally a second review topic to show generality. Embase and Web of Science only if the team has access.

### 4.2 Retrieval architecture (Pillar 1)

- Section-aware chunking of abstracts and full texts, with fixed-token windows as the baseline.
- At least two embedding models compared (general vs biomedical) on domain queries.
- Hybrid BM25 + dense with a cross-encoder, and the precision lift from re-ranking reported.

### 4.3 Knowledge enrichment (Pillar 2)

- **GraphRAG** (brief): the full author-topic-method-citation graph with paper, entity and edge types listed in section 3.3. Citation edges require reference lists. PubMed abstracts do not contain them, so use PMC OA full texts, Europe PMC, or OpenCitations (**verify availability and coverage**).
- **RAPTOR** (brief): paper-, topic- and outcome-level summaries, with an experiment showing big-picture questions that chunk retrieval misses.
- **Derivative artifacts** (marked as secondary in the pillar table; not described in the chapter): evidence tables (one row per study: design, N, intervention, comparator, outcomes), glossary of outcome and method terms. **Open item to confirm with the course team** whether these are expected.

### 4.4 Query and response intelligence (Pillar 3)

- Query transformation measured against the raw query.
- Request and response guardrails, citation generation, and a faithfulness score (LLM-as-judge or NLI) reported as the percentage of fully grounded responses.
- Optional semantic cache with hit rate and latency saving.

### 4.5 Structured bridge (Pillar 4)

- The structured data is the extracted paper table (design, N, drugs, outcomes, MeSH, dates) and the graph metadata.
- **Open item (conflict):** the brief names no SQL interface, but the five-pillar rule requires a Text-to-SQL or structured query interface and router accuracy. The MVP uses a validated template / LLM Text-to-SQL over the `papers` table. Confirm with the course team that this satisfies the pillar.

### 4.6 Evaluation (Pillar 5)

- 50+ held-out retrieval queries with P@k, Recall@k, MRR, NDCG.
- Screening sensitivity and specificity against a human gold standard (the brief's own metrics), with confidence intervals.
- Faithfulness score, human evaluation on 20+ queries (correctness, completeness, clarity, citation quality), ablations, and failure analysis.
- **Open item:** the brief gives no gold standard. Confirm whether team-labelled data or a public screening benchmark (section 6) is acceptable.

### 4.7 Expected findings to confirm or refute

- Automated screening speeds up abstract review by 5–10x (brief) while keeping sensitivity at or above human reviewers. The MVP reports a measured value.
- Dense retrieval and query transformation recover relevant papers that keyword matching misses because of terminology variation.
- Cross-encoder re-ranking improves precision at the top of the list (the lift is to be measured).
- RAPTOR beats chunk-only retrieval on big-picture and aggregate-outcome questions. Graph retrieval beats vector-only on multi-hop questions.
- Flagging borderline papers for human review costs a small share of workload but protects recall.

### 4.8 Items in the brief to verify

- The brief groups pembrolizumab with "PD-L1 inhibitors". Pembrolizumab (and nivolumab) target **PD-1**, while atezolizumab, durvalumab and avelumab target **PD-L1**. Decide whether the intervention definition should read "PD-1/PD-L1 inhibitors". **Verify with the course team.**
- The brief's time figures (1–2 min per abstract; 20–30 min per full text) are used as given for the value counter. Treat them as estimates, not measurements.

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
 PubMed (E-utilities) ─► metadata + abstracts ─► section-aware chunker ─► chunk store (PostgreSQL full-text search/BM25)
 Unpaywall / PMC OA ──► full text ────────────┘          │                 ├─► Qdrant (2 embedding models)
                                                         │                 └─► papers table (PostgreSQL, structured)
                        entity extraction (design, drugs, outcomes, authors, methods)
                                │                                          │
                                ├─► graph (networkx: paper/author/drug/method/topic/institution)
                                └─► RAPTOR summaries (paper -> topic -> outcome)

 PICO form ─► PICO expansion (MeSH, synonyms, brands) ─► screening: BM25 + dense ─► RRF ─► cross-encoder
           ─► per-criterion scores ─► include / exclude / flag for human review ─► audit log

 question ─► request guardrail ─► query transformation ─► router (docs | SQL | graph | RAPTOR | mixed)
          ─► retrieval + (SQL / graph hop / summary) ─► grounded answer with [PMID] citations
          ─► citation + numeric check, NLI faithfulness, abstain ─► UI + scoreboard
```

Suggested stack: Python 3.11, biopython, `sentence-transformers`, `qdrant-client`, `rank_bm25` or PostgreSQL full-text search, `networkx`, scikit-learn (clustering), PostgreSQL, Streamlit or Gradio, optional Ollama (small instruct model) or a cheap API with a local cache.

## 6. Datasets and models from the brief

From the brief:

- **PubMed** (US National Library of Medicine), via biopython or pymed: title, authors, abstract, date, journal, MeSH terms, keywords.
- **Unpaywall API** or institutional access for PDFs by DOI.
- Embase and Web of Science (subscription; noted in the brief, not used in the MVP).
- **RxNorm** or **DrugBank** for drug normalization.
- Methods named: NER or LLM extraction, LDA or semantic clustering for topics, Cochrane Risk of Bias and GRADE for bias assessment (the MVP does not automate these).

Not in the brief (suggested substitutions, all to verify):

- Public screening benchmarks for gold labels, e.g. the SYNERGY dataset or the Cohen drug-review sets, if team labelling is too slow.
- Embeddings: `bge-small-en-v1.5`, `e5-small`, `MedCPT`, `S-PubMedBert`. Re-rankers: `ms-marco-MiniLM-L-6-v2`, `bge-reranker-base`.
- Europe PMC or OpenCitations for citation edges.
- Libraries: Qdrant, networkx, PostgreSQL, Ollama.

## 7. Risks and mitigations

| Risk                                            | Mitigation                                                                                                                     |
| ----------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| Missed relevant papers (false negatives)        | Tune for high sensitivity, flag borderline papers, report sensitivity with confidence intervals, human reviews the flagged set |
| No expert gold standard                         | Two labellers with kappa, a public benchmark as cross-check, and a clear caveat in the UI and report                           |
| Hallucinated studies, PMIDs or numbers          | Citation validation against the corpus, numeric match to the cited text, NLI check, abstention                                 |
| Extraction errors (design, N, HR)               | Store the source sentence, spot-check a sample, and show confidence. Do not use extracted numbers without a citation           |
| NCBI rate limits or outage                      | Cache, API key, snapshot download, offline demo                                                                                |
| Full text unavailable or licence-restricted     | Use OA subsets only, flag missing full text, do not redistribute PDFs                                                          |
| Graph and RAPTOR add cost without measured gain | Ablations against baseline, keep only components that show lift, report negative results                                       |
| CPU-only latency and build time                 | Small embedding models, cross-encoder on top-30 only, cached summaries, extractive fallback without LLM                        |
| Over-trust or misuse as clinical advice         | Disclaimer, refusal of personal treatment questions, human review step in the workflow                                         |
| Brief's intervention definition inaccurate      | Flag PD-1 vs PD-L1 and confirm the working definition with the course team                                                     |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                                                                                                                               |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MVP   | A CPU-only laptop demo screens ~2,000 abstracts from a PICO form, shows sensitivity >= 95% and hours saved on a live scoreboard, answers big-picture, structured and multi-hop questions with PMID citations, and refuses unsafe requests.              |
| Full  | 5,000+ abstracts and 200–500 full texts, GraphRAG and RAPTOR with measured gains, 50+ held-out queries, screening sensitivity / specificity against a gold standard, faithfulness score, human evaluation, ablations and a documented failure analysis. |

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

Use these specialist roles for Research Synthesizer:

1. **PLAN_AGENT:** PICO parsing, screening decision, graph retrieval, RAPTOR synthesis and human-systematic-review escalation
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

## Queue-based production decision: Research Synthesizer

### Queue assessment

**Recommended production choice:** RabbitMQ primary for PubMed and full-text screening jobs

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
    Work[Research Synthesizer workload] --> Q1{Continuous high-volume event stream?}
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
