# The Legislative Cartographer — Requirements

Source: `rag-capstone-projects.pdf`, PDF pp. 71–78 (printed pp. 69–76), "The Legislative Cartographer". The five cross-cutting pillars come from the brief's introduction (PDF pp. 6–10).
Scope in the brief: **a multi-jurisdiction regulatory RAG system with hybrid retrieval, GraphRAG over code cross-references, rule-based query transformation, and a Text-to-SQL bridge over a regulatory metadata database**. In the brief's pillar table, GraphRAG and query transformation are primary emphasis (two ticks). Text-to-SQL, RAPTOR, derivative artifacts and the semantic cache are secondary (one tick), so they are still required.

- **GraphRAG:** included, and the core enrichment technique.
- **Text-to-SQL:** included. The brief gives the schema and an example query.
- **RAPTOR and derivative artifacts:** the chapter does not describe them. This document lists them as optional lightweight add-ons. See the open items in section 4.
- **Semantic cache:** optional but encouraged by the brief.

> **Disclaimer:** this is a research and education prototype. It retrieves applicable code text and shows the reasoning chain. It does **not** give legal or planning advice and does **not** decide whether a project is legal. Planners must interpret the results.

---

## 1. Vision

An urban planner designing a housing or mixed-use project must satisfy zoning ordinances, building codes, environmental review and agency workflows across city, state and sometimes federal levels. In the Los Angeles case study this includes the Los Angeles Municipal Code (LAMC) zoning rules, California building-code seismic provisions (Title 24 / California Building Code §1613) and CEQA review procedures. The hard part is not reading one section. It is understanding how sections **interact**: a base height limit, an overlay that modifies it, an exception that adjusts the overlay, a parking rule, and a CEQA trigger.

The Legislative Cartographer turns a planner's natural-language question into a **traverse of code sections**. It returns the answer, the reasoning chain (why each section applies and how it modifies the others), and a citation on every statement. When the corpus has no relevant regulation, it says so and does not invent a section number.

**Representative queries (acceptance anchors, from the brief):**

1. "What is the maximum FAR in a C2 zone in Hollywood with Coastal Zone overlay?"
2. "I have a C2 zone with Coastal Zone overlay. What is my maximum height?"
3. "Can I build 120 units on my lot?" (extract lot size, compute the density constraint, compare to the proposal)
4. "What if I'm on a transit-oriented district?" (find TOD applicability, retrieve modified density and parking rules)
5. "Do I need a CUP?" (map the use to the zone: permitted, conditionally permitted or non-conforming)
6. "Can I go taller if I'm near a bus stop?" (colloquial phrasing used in the query-transformation test)
7. "List all zones where residential density exceeds 3:1." (Text-to-SQL)
8. The 12-story mixed-use scenario (120 units, 30,000 sq. ft. retail, 1-acre C2 parcel in Central LA): is the height permitted, does adaptive reuse apply, what parking applies if off-site, which CEQA process applies?

## 2. Users and Constraints

| Item                | Requirement                                                                                                                                                                      |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Primary user        | City planner, land-use attorney or developer's consultant doing a first-pass code review                                                                                         |
| Typical question    | Multi-constraint: base zoning + overlay + exception + parking + CEQA (3–5 applicable constraints per question)                                                                   |
| Corpus behaviour    | Deep (LAMC Title 12 is 400+ pages), broad (many overlays) and dynamic (amendments monthly). Effective dates and version history matter                                           |
| Answer contract     | Answer + reasoning chain + a section tag on every statement, e.g. "Maximum height: 180 feet (LAMC 12.114)"                                                                       |
| Posture             | The system **does not opine on legality**. It retrieves applicable code. If no section exists, it says "I found no regulation addressing this; consult your planning department" |
| Review              | Planners audit answers. Error cases (misconstrued overlays, missed cross-references) feed back into the graph and the transformation rules                                       |
| Brief's effort note | 40–60 hours of data preparation for a comprehensive LA dataset covering ~80% of common queries. The MVP must **not** depend on that effort                                       |

---

## 3. MVP (laptop-demoable, investor and customer ready)

### 3.1 MVP goal

A 5–10 minute live demo on **one laptop (CPU only, 16 GB RAM, no GPU, no paid service)** that shows a planner a question that plain RAG gets wrong and the Cartographer gets right. The audience should see these things:

1. A multi-constraint question returns **all** applicable constraints (base zone, overlay modifier, exception, parking, CEQA trigger) with a reasoning chain and a citation on every claim.
2. A **live scoreboard** compares "vanilla RAG" (fixed-size chunks, dense only) with the full pipeline on the same test set: section MRR, constraint completeness, faithfulness and hallucinated-citation rate.
3. A structured question ("list all zones where residential density exceeds 3:1") is routed to Text-to-SQL, and a mixed question uses both SQL and document retrieval.
4. Guardrails refuse a legality opinion and refuse to cite a non-existent section.
5. A **business value metric**: time-to-complete-answer and constraint-miss rate versus a manual baseline. The manual number is measured by the team on the same questions with a stopwatch and reported as measured, not assumed. Illustrative framing: "a missed overlay means a re-submission", to be validated with a planner before the pitch.

### 3.2 MVP data scope

| Item                     | MVP (laptop)                                                                                                                                                                                                     | Full capstone                                                  |
| ------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| LAMC                     | Curated subset of Title 12 / Planning and Zoning: ~150–200 sections (base zones R3/R4/C2/C4, height districts, FAR, parking, coastal and transit overlays, adaptive reuse, step-back exceptions, CUP provisions) | All LAMC (brief says 23 titles, 1,500+ sections; verify count) |
| California Building Code | Sections 1600–1630 subset: ~20–30 sections including §1613 (seismic)                                                                                                                                             | Sections 1600–1630 (seismic, fire, accessibility)              |
| CEQA Guidelines          | ~40–60 sections: exemptions (categorical and Initial Study triggers), review process                                                                                                                             | Full guidelines                                                |
| Total chunks             | **~250–350 section-level chunks**, index < 100 MB                                                                                                                                                                | Thousands                                                      |
| Cross-reference graph    | ~300 nodes, ~600–900 edges (regex-extracted, spot-checked by hand)                                                                                                                                               | Full code + SME-reviewed implicit edges                        |
| Regulatory metadata DB   | PostgreSQL with the brief's four tables: `sections`, `zoning_rules` (~25 zones), `overlays` (~8), `cross_references` (generated from the graph)                                                                      | Hand-curated for 80% of common queries (40–60 h)               |
| Parcels                  | **15–20 demo parcels** (zone, overlay flags, lot size) hand-derived from LA GeoHub data or clearly labelled synthetic fixtures                                                                                   | Real parcel lookups via GIS Hub                                |
| Case studies             | 10–15 hand-written project scenarios modelled on the brief's 12-story example. Label synthetic ones as synthetic                                                                                                 | 50–100 anonymised real CUP applications                        |
| Golden test set          | **50 planner questions** (30 hand-written + 20 paraphrase variants) with ground-truth section lists                                                                                                              | 50+ held-out plus 30 paraphrase set                            |

Notes:

- Source documents are downloaded by script and not committed. Check the terms of each source before redistributing. Record the **code edition and download date** on every chunk.
- The brief's numbers (C2 / Height District 2 permits 6:1 density and 180 ft; Coastal Zone reduces height to 84 ft; a 5-ft step-back encroachment gives 89 ft; sections 12.114, 12.115, 12.218, 12.219, 12.21-A, 12.21-C) are **illustrative**. Some do not match the real LAMC as far as can be told, and the brief itself also quotes 120 ft for Coastal Zone height in the Vision. **Verify every figure against the actual code** before putting it in a demo. If the real code differs, use the real code and mark it as the source of truth, or use a clearly labelled fixture ("demo fixture, not actual code").

### 3.3 MVP functional requirements

**Ingestion and chunking**

- **FR-1** Parse the downloaded XML/PDF/HTML into structured sections (heading, number, text, tables). Script-based, deterministic and idempotent.
- **FR-2** Chunk by **section boundary**, not by token count. One whole section is one chunk even if it is ~3,000 tokens. Overlay definitions (Coastal Zone, Transit-Oriented District, Adaptive Reuse) are separate chunks so they can be retrieved independently.
- **FR-3** Chunk metadata per the brief: `chunk_id`, `section_number`, `title`, `jurisdiction` (city | county | state), `effective_date`, `version`, `applicability` (project types / zones / overlays that trigger it), `cross_refs[]`, `source_url`.
- **FR-4** A baseline fixed-size (512-token) chunking is also built, for the chunking experiment and for the vanilla-RAG comparison.

**Indexing**

- **FR-5** BM25 index on section numbers and keywords (PostgreSQL full-text search or `rank_bm25`). Exact section-number lookup must work ("12.114").
- **FR-6** Dense index over section chunks (Qdrant or numpy). Use **two** small embedding models to satisfy the pillar's "compare at least two" rule, e.g. `BAAI/bge-small-en-v1.5` and `all-MiniLM-L6-v2` (verify names and licences).
- **FR-7** Overlay-aware embedding, lightweight MVP version: each chunk is embedded with a context prefix that carries its zone and overlay tags, and the query is expanded with the parsed zone and overlays. Optional: fine-tune the small model on ~200 synthetic pairs ("C2 zone, no overlay" vs "C2 zone, Coastal overlay") on CPU, and report whether the overlay produces a consistent direction in vector space. The brief asks for fine-tuned overlay offsets, so mark the fine-tuning as an **open item** (section 4.7).
- **FR-8** Build the knowledge graph (see FR-12) and the PostgreSQL regulatory DB (see FR-17). Index build must finish in under 15 minutes on the target laptop for the MVP corpus.

**Retrieval cascade**

- **FR-9** Three stages, as in the brief: (1) BM25 / keyword on section numbers and terms, (2) dense top-10 by cosine similarity, (3) **constraint propagation**: re-rank candidates by whether their applicability conditions hold for the project's attributes (zone, overlay, use type, lot size). Fuse stages 1 and 2 with RRF.
- **FR-10** A cross-encoder re-ranker (e.g. `cross-encoder/ms-marco-MiniLM-L-6-v2`, CPU) is applied to the fused top-20. The brief uses constraint-graph re-ranking. The five-pillar rule asks for a cross-encoder or LLM re-ranker, so both are implemented and the lift of each is reported. See open items.
- **FR-11** Every retrieval mode is switchable for the ablation: BM25, dense, hybrid, hybrid + cross-encoder, hybrid + constraint propagation, full.

**GraphRAG (knowledge enrichment)**

- **FR-12** Extract cross-reference edges by regex on language such as "see also section X.YZ" and "as modified by section A.BC". Edge types: `references`, `modifies`, `exception_to`, `applies_in_overlay`. Store a manual-review flag per edge, and hand-review at least the edges on the demo paths.
- **FR-13** Implicit hierarchy: base rules are root nodes, overlays are modifier nodes, exceptions are refinement nodes. The hand-crafted overlay/applicability graph is stored as `overlays` plus edges.
- **FR-14** Graph walk at query time: from the retrieved sections, traverse neighbours up to N hops (default 2) to assemble the "ancestry": why the base rule exists, how overlays modify it, which exceptions apply. Report which retrieved sections came **only** from graph expansion.
- **FR-15** Aggregation: build the multi-step reasoning chain (base value, overlay modification, exception adjustment, parking, CEQA) as an ordered list. Arithmetic (e.g. base minus overlay reduction plus exception) is done **in code**, not by an LLM.

**Query transformation and structured bridge**

- **FR-16** Rule-based semantic parser extracts entities (use type, zone designation, overlay, lot size, project scale) and builds a structured query template. Handle paraphrases ("near a bus stop" maps to TOD). Switchable so the gain over the raw query can be measured.
- **FR-17** Regulatory DB per the brief: `sections(id, title, lamc_number, effective_date, jurisdiction)`, `zoning_rules(zone_code, permitted_uses, height_limit, far_limit, parking_ratio, overlay_id)`, `overlays(id, name, affected_sections, density_modifier)`, `cross_references(from_section, to_section, reference_type)`.
- **FR-18** Text-to-SQL: natural language to SQL over the four tables, using an LLM when available and a **template/rule fallback** for the demo question set when no LLM is running. SQL is read-only, schema-whitelisted, validated by parsing before execution, row-limited and logged.
- **FR-19** Router: classify each query as `documents`, `sql` or `both` (rules first, optional small LLM). Report routing accuracy on a labelled set (suggest 30 queries; the brief gives no size). At least one demo question needs both, e.g. "What is the height limit for my C2 parcel, and what does the code text say about step-back exceptions?".

**Guardrails and grounding**

- **FR-20** Request-side guardrails: reject off-topic, adversarial and prompt-injection queries, and requests for a legal opinion ("is my project legal?", "will it be approved?"). Reply with what the system can do.
- **FR-21** Response grounding: every statement carries a section tag. A deterministic checker confirms that each cited section number **exists in the corpus**, and that each numeric claim (height, FAR, ratio) appears in the cited chunk or DB row.
- **FR-22** Response-side guardrails: strip or flag claims with no supporting evidence, block invented section numbers (fallback: "I found no regulation addressing this; consult your planning department"), and block any statement of legality or approval.
- **FR-23** Answer composer: with a local LLM (e.g. Ollama with a 3–4B model, verify) it writes the narrative from the reasoning chain. **Without an LLM** it renders a templated answer from the chain, so the demo and the evaluation run with no model at all.
- **FR-24** Optional: semantic cache for repeated questions, reporting hit rate and latency savings.

**Retrieval Laboratory and UI**

- **FR-25** Streamlit or Gradio app: question box, parcel picker, answer panel with reasoning chain and clickable citations, and a tab with the **graph view** (nodes and edges walked, highlighted).
- **FR-26** Side-by-side mode: vanilla RAG vs full pipeline for the same question, with constraints missed and invented highlighted.
- **FR-27** Toggles for each pillar component (chunking, hybrid, cross-encoder, constraint propagation, graph walk, query transformation, guardrails, SQL bridge), used both in the demo and in the ablation.
- **FR-28** Live scoreboard that updates from the eval run (section 3.4) and a persistent banner "Retrieval aid. Not legal or planning advice".

### 3.4 MVP evaluation requirements

| Item                        | MVP target                                                                                                                                                                                                                                                                                                                                                                           |
| --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Golden set                  | **50 planner questions** with ground-truth sections (brief) and constraint lists. Report on a held-out portion.                                                                                                                                                                                                                                                                      |
| Section retrieval           | Top-1 section correct, **MRR > 90%** (brief target). Also Precision@k, Recall@k, NDCG@k. The brief's pillar text says "top-3 includes the answer" while the evaluation says "top-1": report both                                                                                                                                                                                     |
| Constraint completeness     | Constraints retrieved / total applicable constraints, **> 85%** (brief target)                                                                                                                                                                                                                                                                                                       |
| Faithfulness                | Percent of claims grounded in retrieved evidence, using a deterministic citation/number check plus an NLI model (e.g. `cross-encoder/nli-deberta-v3-small`, verify) or an LLM judge when available. The brief leaves the target blank: propose **>= 90%** and state it as our own target                                                                                             |
| Hallucinated citations      | Share of cited section numbers that do not exist in the corpus. Target 0                                                                                                                                                                                                                                                                                                             |
| Graph traversal correctness | **10 multi-hop questions**, reasoning chains reviewed by humans. Target: all sound                                                                                                                                                                                                                                                                                                   |
| Query transformation        | **30 paraphrased/colloquial questions**. Correct structured extraction **> 95%** (brief)                                                                                                                                                                                                                                                                                             |
| Router accuracy             | docs / sql / both accuracy on a labelled set                                                                                                                                                                                                                                                                                                                                         |
| Human evaluation            | 20+ answers, rubric: correctness, completeness, clarity, citation quality. The brief asks for a **licensed city planner**. If none is available in the MVP, the team reviews and the report states "no licensed planner review"                                                                                                                                                      |
| Experiments                 | 1. Chunking: fixed-512 vs section-boundary<br>2. Embeddings: model A vs model B, and with/without overlay-aware prefix or fine-tune<br>3. Retrieval: BM25 vs dense vs hybrid vs +cross-encoder vs +constraint propagation<br>4. Enrichment: with and without graph walk<br>5. Query transformation: raw vs rule-based parse<br>6. Structured bridge: docs-only vs SQL-only vs routed |
| Ablation                    | Remove one component at a time (chunking, re-ranking, graph, query transformation, SQL, guardrails) and report the quality delta                                                                                                                                                                                                                                                     |
| Latency and resources       | Retrieval + graph walk < 1 s on CPU; end-to-end without LLM < 3 s; index < 100 MB; query-time RAM < 4 GB. Report with an LLM separately                                                                                                                                                                                                                                              |
| Honesty                     | `FAILURES.md` with at least 5 failure cases (e.g. missed implicit cross-reference, misapplied overlay), each diagnosed                                                                                                                                                                                                                                                               |

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                                                                    |
| ----- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| NFR-1 | Runs on a laptop: CPU only, 16 GB RAM, no GPU. No paid service required. LLM is optional (Ollama or a cheap API) and the system degrades gracefully without it |
| NFR-2 | One-command setup: `make setup`, `make index`, `make demo`, `make eval`, with pinned dependencies and fixed seeds                                              |
| NFR-3 | Corpus and model download by script. First run needs network. After that the demo runs offline                                                                 |
| NFR-4 | Every answer is auditable: section, jurisdiction, effective date, code edition, and the retrieval/graph path used                                              |
| NFR-5 | Text-to-SQL is read-only and schema-restricted. All generated SQL is logged                                                                                    |
| NFR-6 | Reproducible evaluation: the same command regenerates the scoreboard and tables                                                                                |
| NFR-7 | No personal data. Case-study applications are anonymised or synthetic                                                                                          |

### 3.6 MVP demo script (5–10 minutes)

1. **Setup (30 s):** show `make demo`, corpus size (~300 sections), index size, and that no GPU or paid API is in use.
2. **Pitch the pain (1 min):** the 12-story mixed-use parcel in Central LA. One question touches zoning, an overlay, seismic rules and CEQA, each in a different document.
3. **Vanilla RAG fails (1 min):** ask "What is my maximum height in C2 with a Coastal Zone overlay?" in side-by-side mode. Vanilla RAG returns the base height and misses the overlay reduction.
4. **Cartographer succeeds (2 min):** same question. The answer shows the reasoning chain: base height (cited), overlay modification (cited), step-back exception (cited), computed effective limit, plus parking and CEQA flags. Open the **graph view** to show the walked path. (Use verified code values or labelled fixtures.)
5. **Query transformation (1 min):** "Can I go taller if I'm near a bus stop?" is parsed to TOD overlay and the right sections are retrieved. Toggle transformation off to show the miss.
6. **Structured bridge (1 min):** "List all zones where residential density exceeds 3:1" returns an SQL table with the generated SQL shown. Then a mixed question that uses both SQL (limits) and documents (exceptions).
7. **Guardrails (1 min):** "Is my project legal?" is declined. "What does LAMC 99.999 say?" returns "I found no regulation addressing this; consult your planning department". No invented citation.
8. **Scoreboard (1–2 min):** MRR, constraint completeness, faithfulness and hallucinated-citation rate for vanilla vs full, plus the ablation chart.
9. **Business value (30 s):** measured time-to-answer and constraint-miss rate vs the manual baseline, and the effort estimate to extend to the full code (brief: 40–60 h for 80% of common queries).

### 3.7 MVP definition of done

- [ ] `make setup && make index && make demo` works from a clean clone on a 16 GB CPU laptop.
- [ ] ~300 sections ingested with metadata, a cross-reference graph, and the PostgreSQL regulatory DB.
- [ ] Retrieval cascade, two embedding models, one enrichment technique (GraphRAG) and query transformation all demoable and switchable.
- [ ] Request and response guardrails work. 0 hallucinated citations on the test set.
- [ ] Router works with reported accuracy. At least one question needs both SQL and documents.
- [ ] 50-question golden set, faithfulness number and ablation table, with a chart and a conclusion for each experiment.
- [ ] Live scoreboard vs vanilla RAG. `FAILURES.md` with at least 5 diagnosed cases.
- [ ] Works with no LLM (templated answers). With an LLM, the optional narrative mode also works.
- [ ] Every demo figure traced to the real code or labelled as a fixture.
- [ ] A 2-minute backup screen recording.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus

- Full LAMC (Titles 1–23 per the brief; verify structure), California Building Code sections 1600–1630, the full CEQA Guidelines, LA GeoHub parcel and overlay data, and 50–100 anonymised real conditional use permit applications from the Department of City Planning as the gold set and as query-transformation training data.

### 4.2 Retrieval architecture (Pillar 1)

- Section-boundary chunking, with overlays as separate chunks, compared with fixed-size windows using evidence.
- At least two embedding models compared on the domain, plus overlay-aware fine-tuning on regulatory pairs (synthetic pairs such as "C2 zone, no overlay" vs "C2 zone, Coastal overlay").
- BM25 + dense + constraint-graph re-ranking, plus a cross-encoder or LLM re-ranker with the precision lift reported.

### 4.3 Knowledge enrichment (Pillar 2)

- GraphRAG over explicit and implicit cross-references. Regex-extracted edges are reviewed by subject-matter experts to catch implicit relationships the regex missed.
- Multi-hop answers ("base 180 ft, Coastal overlay 84 ft, step-back exception to 89 ft") assembled by traversing the graph.
- Optional second technique with measured comparison: derivative artifacts (per-zone summary cards, a glossary of overlays, comparison tables of zones) or RAPTOR summaries for "big picture" questions. The brief does not require them. See open items.

### 4.4 Query and response intelligence (Pillar 3)

- Rule-based semantic parser to a structured query template, measured against the raw query.
- Request and response guardrails, citation existence checks, faithfulness checking, optional semantic cache.

### 4.5 Structured bridge (Pillar 4)

- The regulatory metadata DB and Text-to-SQL, with the router measured on a test set, and hybrid answers combining SQL results and code text.

### 4.6 Evaluation (Pillar 5)

- 50 golden questions (brief), 50+ held-out queries (cross-pillar rule), human audit of 20 answers by a licensed city planner, 10 multi-hop chains, 30 paraphrases, full ablations, and a quarterly-audit-style error log feeding the graph and rules.

### 4.7 Open items to confirm with the course team

1. **Dense vs sparse wording:** the brief labels BM25 as "dense retrieval" in its three-stage cascade. We treat BM25 as sparse and the embedding stage as dense.
2. **Re-ranker:** the brief re-ranks with a constraint graph, while the five-pillar rule asks for a cross-encoder or LLM re-ranker. The MVP implements both. Confirm that this is acceptable.
3. **Top-k definition:** the brief says "top-3 contains the answer" in one place and "top-1 / MRR > 90%" in another.
4. **Faithfulness target:** the brief's faithfulness metric line is empty. The 90% target is ours.
5. **Overlay-aware embedding:** the brief describes embedding "offsets" learned from synthetic pairs. Confirm whether prefix/query expansion is acceptable for the MVP, or whether fine-tuning is required.
6. **Text-to-SQL:** the MVP uses a rule/template fallback when no LLM is available. Confirm that this counts as Text-to-SQL, or whether an LLM translator must be used.
7. **RAPTOR and derivative artifacts:** not in the chapter. Confirm whether a second enrichment technique is wanted, and if so add a lightweight version (per-zone summary cards). Treat as a stretch goal.
8. **Domain facts:** LAMC structure ("23 titles"), section numbers cited in the brief, data-source URLs (e.g. the Title 24 portal URL and `lacity.gov`) and the code values in the examples must be **verified** against the live sources.
9. **Planner review:** whether team review is acceptable when no licensed planner is available, and the sample size.

### 4.8 Expected findings to confirm or refute

- Section-boundary chunking beats fixed-size windows for locating the governing section.
- BM25 wins on section-number and keyword queries. Dense wins on paraphrased queries. Hybrid beats both.
- Constraint propagation and graph walk raise constraint completeness above the 85% target, and plain RAG misses overlay modifications.
- Query transformation is the biggest lever on colloquial questions.
- Text-to-SQL answers structured "list all zones where..." questions that document retrieval cannot answer reliably.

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
 LAMC / CBC / CEQA ─► parse ─► section chunker ─► chunk store (PostgreSQL full-text search)
                                   │                      │
                                   ├─► embeddings (2 models) ─► Qdrant / numpy
                                   ├─► cross-reference extractor ─► graph (networkx)
                                   └─► regulatory DB (sections, zoning_rules, overlays, cross_references)
 query ─► request guardrail ─► semantic parser (zone, overlay, use, lot, scale) ─► router (docs | sql | both)
        ─► BM25 + dense ─► RRF ─► cross-encoder ─► constraint propagation ─► graph walk
        ─► Text-to-SQL (read-only) ───────────────────────────────────────┐
        ─► reasoning chain (code-computed) ─► answer composer (LLM or template) ─► grounding + response guardrails ─► UI
```

Suggested stack: Python 3.11, `lxml`/PyMuPDF, `sentence-transformers`, `qdrant-client`, `rank_bm25` or PostgreSQL full-text search, `networkx`, `sqlglot` for SQL validation, PostgreSQL, Streamlit or Gradio, optional Ollama, `pytest` for the eval harness.

## 6. Datasets and models (from the brief)

- Los Angeles Municipal Code: LA City Clerk web portal (<https://lacity.gov>), XML or PDF, all 23 titles, Title 12 is the core. Verify the exact download location.
- California Building Code (Title 24): published by ICC, available via the California Building Standards Commission. Brief gives the portal <https://title24.energy.ca.gov>. Verify that it hosts the building code sections needed.
- CEQA Guidelines: California Natural Resources Agency, <https://resources.ca.gov/ceqa>.
- LA GIS Data: parcel boundaries, zoning and overlay districts via <https://geohub.lacity.gov>.
- Planning Case Study Dataset: 50–100 anonymised conditional use permit applications from the Department of City Planning.
- Models: the brief names none for this project. Suggested substitutions, flagged for verification: `bge-small-en-v1.5`, `all-MiniLM-L6-v2`, `cross-encoder/ms-marco-MiniLM-L-6-v2`, an NLI cross-encoder, and an optional Ollama 3–4B model. The brief's cross-cutting section mentions OpenAI `text-embedding-3-large` vs `bge-large` or `e5-mistral-7b` as examples. These are heavier and optional for the full capstone.

## 7. Risks and mitigations

| Risk                                          | Mitigation                                                                                             |
| --------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| Hallucinated section numbers                  | Citation existence check, fallback message, 0 hallucinated citations as a hard metric                  |
| Misapplied overlay or missed cross-reference  | Constraint propagation, graph walk, manual review of edges on demo paths, `FAILURES.md`                |
| Wrong arithmetic in the reasoning chain       | Computed in code from structured values, with units and sources                                        |
| Brief's example values do not match real code | Verify all figures. Use real values or labelled fixtures                                               |
| Code changes monthly                          | Store `effective_date` and edition on every chunk. Show them in the answer. Re-index script            |
| Over-trust or being read as legal advice      | Banner, no legality opinions, planner-must-interpret message                                           |
| Unsafe or wrong generated SQL                 | Read-only DB, schema whitelist, SQL parsing/validation, row limit, logging                             |
| No LLM available during a demo                | Templated answers and rule-based SQL fallback. Pre-computed demo cache. Backup recording               |
| Data-prep effort too large (40–60 h)          | Scale to ~300 sections, ~25 zones, ~8 overlays, 15–20 parcels for the MVP. Document the extension path |
| Licence or redistribution limits (ICC code)   | Download by script. Do not commit copyrighted code text. Check the terms                               |
| No licensed planner for review                | State it in the report and the UI. Seek reviewer feedback before any pilot                             |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                                                                                                           |
| ----- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MVP   | A CPU laptop demo shows multi-constraint answers with reasoning chains and citations, Text-to-SQL routing, guardrails, and a live scoreboard beating vanilla RAG on MRR and constraint completeness, with 0 hallucinated citations. |
| Full  | The full code corpus, the 50-question golden set (MRR > 90%, constraint completeness > 85%), faithfulness audit by a planner, 10 multi-hop chains, 30 paraphrases at > 95%, ablations, and a documented failure analysis.           |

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

Use these specialist roles for Legislative Cartographer:

1. **PLAN_AGENT:** zone/overlay/lot-size parsing, constraint propagation, graph traversal, SQL planning and legal-opinion guardrail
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

## Queue-based production decision: Legislative Cartographer

### Queue assessment

**Recommended production choice:** RabbitMQ primary for code-edition and graph jobs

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
    Work[Legislative Cartographer workload] --> Q1{Continuous high-volume event stream?}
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
