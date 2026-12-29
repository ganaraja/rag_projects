# The Curriculum Weaver — Requirements

Source: `rag-capstone-projects.pdf`, pp. 151–161 as printed (PDF pages 153–163), "The Curriculum Weaver". The cross-cutting "Five Pillars" rules are from the introduction (printed pp. 3–10).
Scope in the brief: **hierarchical knowledge synthesis for personalised, depth-calibrated learning paths** from textbooks, lecture notes, papers and code.

- **Included by the brief:** RAPTOR (the "primary" enrichment technique, three depths: intro / intermediate / advanced), derivative artifacts (depth rewrites and code walkthroughs), a concept-aware cascade retriever, and SQL over concepts, prerequisites, textbooks, chapters and student interactions (Text-to-SQL, described as secondary: "not the primary RAG mechanism").
- **Not described as an approach:** GraphRAG. The brief's affinity table marks it as required-but-secondary, yet the text only describes a curriculum (prerequisite) graph, not entity-relation extraction. See open item 4.1.
- **Not in the brief:** a vision or LLM-centric tutoring chat. The output is a **study path with source attribution**, not a free-form answer.

> **Educational notice:** this is a research and education prototype. Synthesised text and math can be wrong. Every equation shown must be traceable to a source passage, and the prototype is not a replacement for a course instructor.

---

## 1. Vision

A first-year PhD student starts research on attention mechanisms. She knows linear algebra and backprop, but not transformers. A link list is useless to her. She needs a coherent explanation that starts at her baseline, climbs through prerequisites in the right order, uses the right depth, and cites each source. The system must:

- infer her **baseline** (linear algebra, backprop) and **target** (transformer attention) from the query,
- retrieve across Boyd's notes on matrix calculus, the Vaswani et al. paper, Hugging Face tutorial notebooks and lecture notes,
- **order** the passages by prerequisites and bind them with short transition text,
- calibrate the **depth** (intro / intermediate / advanced), and include at least one intuition, one derivation and one code example,
- ground every claim in its source and check that quoted equations appear verbatim.

The same concept (e.g. gradient descent) appears at several depths in one textbook, and the system must not conflate them.

**Representative queries (acceptance anchors):**

1. "Explain self-attention at a mathematical level; I understand linear algebra and backprop but not transformers."
2. "Teach me attention mechanisms." (the brief's vague-query success criterion)
3. "Explain neural networks." (too broad; the system must infer depth, focus and prerequisite gaps)
4. "How does dropout relate to regularization?"
5. "What are all the prerequisites I need to understand backpropagation?" (recursive SQL)
6. "Which textbooks cover backpropagation at the advanced level?" (join and filter by depth)
7. "What other concepts do students who understand attention also study?" (co-occurrence over interaction logs)

## 2. Users and Constraints

| Item               | Requirement                                                                                                                              |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Primary user       | First-year PhD or advanced Master's student in a graduate ML programme (MIT 6.819 or Stanford CS 224N style)                             |
| Secondary users    | Instructors and TAs who want a gold curriculum and an audit of what students are shown                                                   |
| Student background | Undergraduate ML, but uneven depth in linear algebra, probability and neural networks                                                    |
| Access             | Distributed students, some asynchronous or international with limited library access. Open and freely downloadable sources are preferred |
| Content mix        | Textbooks, lecture notes, papers, blog posts (Distill), code notebooks. Each needs a different chunking and synthesis strategy           |
| Pedagogy           | A student cannot read about transformers before attention, or backprop before derivatives. **Ordering is part of correctness**           |
| Trust posture      | Wrong mathematics or false attribution is a serious flaw. The system must cite, quote verbatim and hedge on unsettled research questions |
| Privacy            | Student interaction logs are personal data. The MVP uses synthetic logs. Real logs need IRB approval and anonymisation                   |

---

## 3. MVP (laptop-demoable, investor and customer ready)

### 3.1 MVP goal

A 5–10 minute live demo on **one laptop (CPU only, 16 GB RAM, no GPU, no paid service)**. A local LLM (Ollama) or a cheap API is optional. Without an LLM the system degrades gracefully to extractive summaries and template transitions. The audience should see:

1. A vague or mismatched query ("teach me attention mechanisms") becomes a **depth-calibrated, prerequisite-ordered study path** in seconds, with a baseline/target readout.
2. The same concept shown at **three depths** (RAPTOR summaries and derivative rewrites), with the depth switching when the student profile changes.
3. Every step carries a **citation** (source, chapter or section, page), and quoted equations pass a **verbatim check** against the source.
4. Structured questions ("all prerequisites for backpropagation", "textbooks covering it at the advanced level") are answered from SQL, and one question needs both SQL and prose.
5. A **live scoreboard** compares a plain keyword-search baseline with the Weaver on prerequisite-order violations, depth match, concept coverage, citation accuracy and faithfulness.

**Business value metric (shown on the scoreboard):** _study-plan assembly time and error rate._ Assembling a cross-source reading list by hand takes an expert or TA an assumed 60–120 minutes (an assumption to verify with 2–3 TAs, not a measured fact). The system produces one in under 10 seconds with a measured prerequisite-violation rate and citation accuracy. Report "TA hours saved per 100 students" using the verified assumption and state the assumption on screen.

### 3.2 MVP data scope

| Item                 | MVP                                                                                                                                                                                                                                             | Full capstone                                                                                 |
| -------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| Textbook material    | **~5 chapters of Goodfellow et al.** (numerical computation, feedforward nets, regularization, optimization) plus **Boyd Ch. 9** and EE364A gradient-method slides (~150–200 pages). Fallback if licences block it: d2l.ai (verify its licence) | Goodfellow, Boyd, Murphy, Sutton & Barto in full                                              |
| Lecture notes        | ~10 MIT OCW 18.06 pieces and ~6 OCW 6.034 notes (neural nets, backprop)                                                                                                                                                                         | 6.819, 6.034, 18.06, CS229, CMU 10-725                                                        |
| Blog posts           | 5 Distill.pub posts (attention, momentum, feature visualisation)                                                                                                                                                                                | A wider Distill set                                                                           |
| Papers               | ~12 arXiv cs.LG papers (Vaswani 2017, Adam, dropout, batch norm, ResNet, LeCun 1998, ...)                                                                                                                                                       | cs.LG / cs.AI, last 5 years plus foundational papers                                          |
| Code                 | ~12 notebooks and scripts (PyTorch tutorials, Hugging Face notebooks, the Annotated Transformer, a NumPy gradient-descent script)                                                                                                               | Papers with Code linked repos, more HF notebooks                                              |
| Corpus size          | **~50 sources, ~1,500–2,000 chunks, ~1.5M tokens**                                                                                                                                                                                              | Thousands of chunks (brief's corpus-complexity rule: 1,000+ docs for bring-your-own projects) |
| Concepts             | **30 concepts** in the prerequisite graph (hand-built), **5 core concepts** with gold paths at 3 depths: gradient descent, backpropagation, regularization/dropout, self-attention, momentum/Adam                                               | 30–50 concepts, 5–10 core concepts with gold paths                                            |
| RAPTOR               | 30 concepts × 3 depths = **90 summaries**, plus one cluster level above                                                                                                                                                                         | All concepts, deeper trees                                                                    |
| Derivative artifacts | Three-depth rewrites for the 5 core concepts, and code walkthroughs (NumPy original, annotated intro, JAX advanced) for gradient descent and attention                                                                                          | All concepts                                                                                  |
| SQL data             | `concepts`, `prerequisites`, `textbooks`, `chapters` (real metadata), `student_interactions` (**synthetic**, ~2,000 rows, 40 simulated students, labelled as such)                                                                              | Real logs from 20–30 volunteers over 4–6 weeks (IRB)                                          |
| Test set             | **30 queries** (see 3.4). Stretch to 50                                                                                                                                                                                                         | 50+ held-out queries (cross-pillar rule)                                                      |

Sources are downloaded by script, not committed. Verify the licence of each source (MIT OCW is CC BY-NC-SA, verify per course; Distill is CC BY, verify per post; the Goodfellow site and Murphy's 2012 book have redistribution limits). **Record the edition, URL and retrieval date** of each source. The brief names Murphy's _Machine Learning: A Probabilistic Perspective_, which is not freely downloadable. Substituting the open _Probabilistic Machine Learning: An Introduction_ draft is a flagged substitution.

### 3.3 MVP functional requirements

**Ingestion and chunking**

- **FR-1** Extract text from PDF and HTML (PyMuPDF, trafilatura or BeautifulSoup). Preserve headings, equations (LaTeX or Unicode as extracted), code blocks and figure captions. Keep a per-source raw-text snapshot for the verbatim equation check.
- **FR-2** Concept-driven chunking: one pedagogical unit per chunk (definition, worked example, proof, derivation, code cell, or intuition paragraph), roughly 500–1,500 tokens, split on subsection boundaries and not on fixed windows. A fixed-size baseline is kept for comparison.
- **FR-3** Chunk metadata follows the brief: `chunk_id`, `source` (textbook or site, chapter, author, page), `depth` (intro | intermediate | advanced), `concept_tags[]`, `prerequisites[]`, plus `chunk_type` (definition | derivation | example | code | intuition | application) and `year`. Depth is labelled by rules (source level, math density) with a small LLM or a cross-check as an option. Report the depth-label agreement on a hand-labelled sample of 50 chunks.
- **FR-4** Build the PostgreSQL structured store with the brief's tables: `concepts(concept_id, name, definition, depth_level)`, `prerequisites(concept_id, prerequisite_concept_id)`, `textbooks(textbook_id, title, author, year)`, `chapters(chapter_id, textbook_id, concept_set, page_range)`, `student_interactions(student_id, concept_id, interaction_type, timestamp, duration)`. The prerequisite graph is hand-built for 30 concepts and cross-checked against the table of contents order in the textbooks.

**Indexing and enrichment**

- **FR-5** BM25 (PostgreSQL full-text search or `rank_bm25`) for concept names and technical keywords.
- **FR-6** Dense index (Qdrant, CPU) with a small open model (`bge-small-en-v1.5` or `e5-small-v2`). **Compare at least two models** (e.g. add `all-MiniLM-L6-v2`) on the MVP test set. Check the brief's embedding-space property: "SGD" to "Adam" is closer than "SGD" to "Bayesian networks" (report a small distance table).
- **FR-7** RAPTOR-style tree: cluster chunks by concept (UMAP plus GMM, or agglomerative clustering as a lighter fallback), then summarise each cluster at three depths. Parents link to sub- and super-concepts. With an LLM (Ollama, small model) summaries are abstractive. **Without an LLM** they are extractive (key-sentence selection, depth-specific templates) and flagged "extractive". Pre-generated summaries are cached so `make demo` never needs an LLM.
- **FR-8** Derivative artifacts for the 5 core concepts: the three-depth rewrites, and code walkthroughs (original NumPy, annotated intro version, advanced JAX version showing autodiff and vectorisation). Every artifact stores its **source chunk IDs** and a `generated_by` stamp (LLM or extractive). Code walkthroughs are executed once in a build-time smoke test.
- **FR-9** The index build reports size, time and per-stage counts. Target: build under 20 minutes without an LLM, on a laptop CPU (verify).

**Retrieval pipeline (Pillar 1)**

- **FR-10** Query parsing extracts the **learning goal** and the **knowledge baseline** from free text (rule-based first; optional small LLM). Where the baseline is missing, take it from the student profile and the interaction log, or ask one short question.
- **FR-11** Concept graph lookup: map the goal to concepts, then find a prerequisite path of increasing complexity (graph traversal, or a recursive SQL query as in the brief).
- **FR-12** Hybrid search: BM25 plus dense, fused with RRF, filtered by depth level and source type.
- **FR-13** Re-ranking cascade scaled from the brief's 3–4 stages: first pass **~50 candidates** (the brief uses 100–200 on the full corpus) → collocate and de-duplicate by concept → rerank by relevance and pedagogy with a CPU cross-encoder (e.g. `ms-marco-MiniLM-L-6-v2`, verify) plus a prerequisite/depth scorer → diversity pass (at least one intuition, one derivation, one code example) → **top 6–8**. A recency bias applies to fast-moving topics, while foundational papers stay in.
- **FR-14** Pedagogical coherence step: score whether each passage follows from the previous one for this student (rules plus embedding similarity, or an LLM judge as an option).

**Query and response intelligence (Pillar 3)**

- **FR-15** Request-side guardrails: reject off-topic, nonsensical or prompt-injection queries (a rule list plus an embedding-similarity check to the ML-curriculum scope). Return a short refusal with a suggestion.
- **FR-16** Query transformation, switchable for measurement: (a) rule-based intent expansion ("why" asks for intuition, "derive" asks for a formal proof, "implement" asks for code), (b) breadth handling that infers depth, focus and prerequisite gaps for broad queries like "explain neural networks", and optionally (c) HyDE. Report the lift against the raw query.
- **FR-17** Synthesis engine: topologically order the selected passages by the prerequisite graph. Add **transition text** between steps ("Having understood matrix multiplication, we can now see why QKᵀ computes attention weights"). With an LLM the transitions are generated and checked. Without one, they are templates that name the previous and next concept. Code examples are shown with syntax highlighting and a line-by-line explanation.
- **FR-18** Response grounding: every statement carries an inline citation to a source chunk (author, title, chapter, page). Attribution is separate per source, as in the brief's gradient-descent example (Goodfellow Ch. 8 vs Boyd Ch. 9).
- **FR-19** Response-side guardrails (the brief's three checks): (1) **quoted equations appear verbatim** in the cited chunk (normalised whitespace and LaTeX), otherwise they are suppressed or marked "unverified"; (2) derived equations follow from the prior passages (rule-based check on the symbol set, plus an optional symbolic check with `sympy` for a handful of identities); (3) **no certainty about open research questions** (hedging phrases are added when a claim has no textbook-level support or the source says "open problem"). Also strip PII from any logged text.
- **FR-20** Depth calibration: adjust the RAPTOR depth from explicit signals (a "too easy / too hard" control, a proficiency selector) and implicit ones (dwell time and past interactions in the log).

**Structured bridge (Pillar 4)**

- **FR-21** Router: classify each query as **prose** (document retrieval), **structured** (SQL), or **both**. Rules first, with an optional small LLM. Report routing accuracy on a labelled set.
- **FR-22** Natural-language-to-SQL for the brief's three example classes: a recursive prerequisite query, a join over chapters, concepts and textbooks filtered by depth, and a co-occurrence query over `student_interactions`. The MVP uses **parameterised templates with concept-name resolution**. An optional LLM generates SQL, validated as read-only `SELECT` over the known schema. Always show the SQL.
- **FR-23** At least one "both" question, e.g. the attention scenario: the prerequisite path and the missing baseline come from SQL, and the passages come from retrieval.

**UI and lab**

- **FR-24** Streamlit or Gradio app: a student-profile panel (baseline, level, goal), a study-path view with numbered steps, depth badges, citation chips and expandable evidence, and a "too easy / too hard" control that re-weaves the path live.
- **FR-25** A retrieval lab with side-by-side modes: keyword-only baseline, BM25, dense, hybrid, and hybrid + cascade, with or without RAPTOR and depth filtering.
- **FR-26** A prerequisite-graph viewer (networkx or pyvis) that highlights the chosen path and the student's known concepts.
- **FR-27** A live scoreboard panel (see 3.4) and a visible "LLM on/off" and "offline" badge.
- **FR-28** An optional semantic cache for repeated queries, reporting hit rate and latency saved (encouraged by the brief's guidance; see open item 4.6).

### 3.4 MVP evaluation requirements

| Item                     | MVP target                                                                                                                                                                                                                                                                                                                                                                                               |
| ------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Test set                 | **30 queries**: 10 concept lookups at mixed depths, 10 learning-path requests (including vague ones), 5 structured or both, 5 adversarial or off-topic. Gold relevance labels and 5 gold paths at 3 depths. Stretch to 50. The brief gives no query count, so this is a proposal                                                                                                                         |
| Retrieval metrics        | Precision@k, Recall@k, MRR, NDCG@10 against the keyword baseline and each stage of the cascade                                                                                                                                                                                                                                                                                                           |
| Depth calibration        | Share of path steps at the correct depth for the profile. Baseline: no depth filter                                                                                                                                                                                                                                                                                                                      |
| Prerequisite ordering    | Number of order violations and Kendall-tau against the gold path. Target: 0 violations on the 5 gold concepts                                                                                                                                                                                                                                                                                            |
| Completeness             | Coverage of the required concepts in the gold path, and a rubric check that the path answers the question without gaps                                                                                                                                                                                                                                                                                   |
| Coherence                | Rubric score 1–5 (LLM-as-judge if available, otherwise 2 humans on 10 paths). State which was used                                                                                                                                                                                                                                                                                                       |
| Citation accuracy        | Manual audit of 20 synthesised paths: share of attributions that are correct, plus the false-attribution count                                                                                                                                                                                                                                                                                           |
| Mathematical correctness | Share of displayed equations that pass the verbatim check, plus a `sympy` or expert check on a small set                                                                                                                                                                                                                                                                                                 |
| Faithfulness             | Share of claims grounded in cited chunks (NLI cross-encoder or LLM-as-judge). Report the percentage of fully grounded paths                                                                                                                                                                                                                                                                              |
| Router and SQL           | Routing accuracy on the labelled queries. SQL execution accuracy on the 3 query classes, with answers compared to gold                                                                                                                                                                                                                                                                                   |
| Experiments              | Proposed for the MVP, derived from the brief's claims:<br>1. Chunking: fixed-size vs concept-driven<br>2. Sparse vs dense vs hybrid by query type<br>3. Cascade stage-by-stage lift (relevance, pedagogy, diversity)<br>4. Raw chunks vs RAPTOR vs derivative artifacts on "big picture" and depth-specific queries<br>5. Query transformation vs raw query, with and without the concept graph ordering |
| Ablations                | Remove one component at a time (depth filter, RAPTOR, derivative artifacts, query transformation, re-ranking, graph ordering, SQL router) and report the quality delta                                                                                                                                                                                                                                   |
| Latency                  | Report the end-to-end time without an LLM (target a few seconds, verify) and with a local LLM (streamed). Report cold start and a warm run                                                                                                                                                                                                                                                               |
| Honesty                  | `FAILURES.md` with at least 5 failure cases and a short diagnosis                                                                                                                                                                                                                                                                                                                                        |

**Live scoreboard during the demo:** baseline keyword search against the Weaver on the 5 demo queries, showing prerequisite violations, depth-match %, concept coverage %, citation accuracy %, verbatim-equation pass %, faithfulness %, and time to path.

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                                        |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------- |
| NFR-1 | Runs on a laptop with 16 GB RAM and no GPU. No paid service is needed. The LLM is optional and local (Ollama) or a cheap API       |
| NFR-2 | Graceful degradation: no LLM means extractive summaries and template transitions, and the UI shows which mode is active            |
| NFR-3 | One-command setup (`make setup`, `make index`, `make demo`, `make eval`) with pinned dependencies and fixed seeds                  |
| NFR-4 | Every output is auditable: source, chapter, page, edition, retrieval date, chunk ID and a build version                            |
| NFR-5 | Student data is synthetic in the MVP. Any real logs are anonymised and stored only with consent and IRB approval                   |
| NFR-6 | Setup on a clean machine in about 15 minutes after downloads, and `make demo` starts in under 1 minute from a built index (verify) |
| NFR-7 | The corpus is downloaded by script, the licences are recorded in `SOURCES.md`, and no redistributed PDFs are committed             |

### 3.6 MVP demo script (acceptance test)

1. **Setup shot:** show `make demo` and the status bar (offline, LLM on or off, corpus: ~50 sources, ~1,800 chunks, 90 summaries).
2. **Keyword baseline:** "teach me attention mechanisms" in plain keyword search returns a flat, unordered list of mixed depths.
3. **The Weaver:** the same query returns a profile readout (baseline and target) and a 6–8 step path, ordered from matrix multiplication and softmax to query-key-value attention, then Vaswani et al., then a Hugging Face or Annotated Transformer notebook. Depth badges and citation chips are visible.
4. **Depth switch:** change the profile from beginner to advanced, or press "too hard", and the gradient-descent step swaps from the intro to the advanced treatment (Armijo backtracking, second-order conditions).
5. **Math guardrail:** open a step and show the quoted equation matching the source verbatim. Then show a deliberately altered equation being flagged "unverified".
6. **Structured bridge:** "What are all the prerequisites I need to understand backpropagation?" returns the recursive SQL result with the SQL shown. "Which textbooks cover backpropagation at the advanced level?" returns the join. Run the attention scenario as a "both" question.
7. **Safety and scope:** an off-topic or prompt-injection query is refused, and an open-research-question query gets a hedged answer.
8. **Scoreboard:** the live baseline-vs-Weaver table and the business metric (study-plan assembly time and error rate, with the assumption stated). Close on the ablation chart.

### 3.7 MVP definition of done

- [ ] `make setup`, `make index`, `make demo` and `make eval` work from a clean clone on a 16 GB CPU laptop. No paid service is needed.
- [ ] The corpus subset is built (~50 sources) and `SOURCES.md` records licences and editions.
- [ ] Concept-driven chunking, hybrid retrieval, the cascade with the diversity pass, and the depth filter are demoed.
- [ ] RAPTOR (90 summaries) and the derivative artifacts exist, and the LLM-off fallback works.
- [ ] Query transformation, request and response guardrails (verbatim equation check), and citations are implemented.
- [ ] SQL tables are populated, the router has an accuracy figure, and one "both" query works.
- [ ] The 30-query test set, 5 gold paths, the 5 experiments and the ablation table each have a chart and a conclusion.
- [ ] `FAILURES.md` and a note that student logs are synthetic and no instructor validated the gold paths (if that is the case).
- [ ] A 2-minute backup screen recording.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus and open items

- The full set of textbooks (Goodfellow, Boyd, Murphy, Sutton & Barto), lecture notes (OCW 6.819, 6.034, 18.06; CS229; CMU 10-725), Distill posts, arXiv cs.LG and cs.AI papers of the last 5 years, Papers with Code linked repos and Hugging Face tutorial notebooks.
- **Open item to confirm with the course team (GraphRAG):** the brief does not describe GraphRAG, only a curriculum graph. A light option is to extract concept-relation triples (e.g. "Adam extends SGD", "dropout is a regularizer") from chunks to enrich the prerequisite graph, and to test multi-hop questions.
- **Open item (Papers with Code):** the brief relies on it for code-text alignment. Verify whether the service is still available, and otherwise use the Hugging Face Hub or GitHub links.
- **Open item (6.819):** the brief lists MIT 6.819 on OCW. Verify the course ID and content availability.

### 4.2 Retrieval architecture (Pillar 1)

- Concept-driven chunking (definition, worked example, proof) compared with fixed windows.
- At least two embedding models compared. The brief asks for a model **fine-tuned on educational text**. **Open item:** confirm whether fine-tuning is expected, or whether comparing off-the-shelf models with a small contrastive fine-tune as a stretch is enough.
- Hybrid BM25 plus dense with the 3–4 stage cascade: 100–200 candidates, relevance and pedagogy rerank to the top 20, diversity to the final 5–8.

### 4.3 Knowledge enrichment (Pillar 2)

- RAPTOR is primary: cluster by concept, summarise at three depths, build the concept hierarchy.
- Derivative artifacts: three-depth rewrites and code walkthroughs (NumPy, annotated, JAX).
- Show that RAPTOR answers "big picture" questions that chunk-level retrieval misses, and that depth-specific artifacts improve depth-calibration scores.
- Two or more techniques with a measured comparison earn recognition (cross-pillar rule). RAPTOR plus derivative artifacts already meets this.

### 4.4 Query and response intelligence (Pillar 3)

- Query transformation measured against the raw query, with intent, depth and prerequisite-gap inference.
- Request and response guardrails, a faithfulness score, and the three math checks (verbatim equations, logical derivation, hedging on unsettled questions).
- A semantic cache is optional but encouraged. **Open item:** the brief's matrix marks it secondary for this project. Confirm that reporting hit rate and latency saved is enough.

### 4.5 Structured bridge (Pillar 4)

- The SQL tables from the brief, with real interaction logs from the student study.
- The brief calls Text-to-SQL "not the primary mechanism" but the five-pillar rule requires a text-to-SQL or structured interface, a router with measured accuracy, and a both-sources question. **Open item:** confirm whether template-based NL-to-SQL is acceptable or whether LLM-generated SQL is required.

### 4.6 Evaluation (Pillar 5)

- A held-out set of 50+ queries with the standard retrieval metrics, plus the five pedagogical metrics (coherence, completeness, depth calibration, citation accuracy, mathematical correctness).
- A gold curriculum for 5–10 core concepts at three depths, with manually curated paths.
- Student queries from real enrolments (IRB approval needed), and a validation set built from Piazza or r/MachineLearning threads scored against expert answers.
- Human evaluation on 20+ queries with a rubric (correctness, completeness, clarity, citation quality), the ablation study, and a failure analysis.
- A user study with 20–30 volunteers for 4–6 weeks, logging queries, retrieved passages, dwell time and thumbs up/down, and follow-up quizzes against a keyword-search baseline.
- **Open item:** the brief's test-set size for core concepts (5–10) differs from the cross-pillar 50-query rule. This document follows 50+ queries and 5–10 gold concepts.

### 4.7 Expected findings to confirm or refute

The brief gives no numeric targets. These are hypotheses, not claims.

- Pure keyword search conflates depths and misses semantic relations such as dropout and regularization.
- A depth filter plus RAPTOR summaries raises depth-calibration accuracy over raw chunk retrieval.
- Graph-ordered synthesis removes prerequisite-order violations that plain relevance ranking causes.
- The diversity pass increases the share of paths with an intuition, a derivation and a code example.
- A student following the Weaver path scores better on a follow-up quiz than with the keyword-search baseline (the brief's success criterion).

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
 Textbooks / OCW / Distill / arXiv / notebooks ─► extract ─► concept-driven chunker ─► chunk store (PostgreSQL full-text search)
                                                                    │                        │
                                                                    ├─► Qdrant (small local embeddings)
                                                                    ├─► RAPTOR: cluster ─► 3-depth summaries ─► tree
                                                                    ├─► derivative artifacts (rewrites, code walkthroughs)
                                                                    └─► SQL: concepts, prerequisites, textbooks, chapters, interactions
 query ─► request guardrail ─► query parse + transform (goal, baseline, intent)
        ─► router (prose | SQL | both) ──► SQL / recursive prerequisite query
        ─► BM25 + dense (RRF, depth filter) ─► cascade: dedupe ─► pedagogy rerank ─► diversity
        ─► topological ordering ─► transitions ─► response guardrail (verbatim math, citations)
        ─► study path UI + scoreboard
```

Suggested stack: Python 3.11, PyMuPDF, trafilatura, `sentence-transformers`, `qdrant-client`, PostgreSQL, scikit-learn and UMAP (RAPTOR clustering), networkx, Streamlit or Gradio, Pygments, `sympy`, optional Ollama (a small model, verify which one runs well on CPU), optional JAX (CPU).

## 6. Datasets and models from the brief

- MIT OpenCourseWare: 6.819 (Deep Learning), 6.034 (AI), 18.06 (Linear Algebra). <https://ocw.mit.edu> (verify course IDs and licences).
- Boyd's convex optimization materials (Stanford EE364A/B). The brief cites cvxr.com. The textbook is also at <https://web.stanford.edu/~boyd/cvxbook/> (verify).
- Goodfellow et al., _Deep Learning_: partial chapters and errata (verify licence). Murphy, _Machine Learning: A Probabilistic Perspective_ (substitution to flag). Sutton & Barto.
- Distill.pub: <https://distill.pub>.
- arXiv cs.LG and cs.AI, the last 5 years plus foundational papers (Vaswani et al. 2017, LeCun et al. 1998). <https://arxiv.org>.
- Papers with Code (verify status) and Hugging Face Hub tutorial notebooks.
- Educational datasets: SQuAD (adapted to ML quiz questions), PeerRead (pedagogical quality judgements), Piazza archives (instructor permission and anonymisation).
- Concept prerequisite graph: built by hand with a domain expert for 30–50 concepts, and mined from tables of contents (Goodfellow, Boyd, Murphy).
- Student interaction data: 20–30 volunteers for 4–6 weeks (full capstone). Synthetic in the MVP.
- Models: not named in the brief. Suggested open embeddings (`bge-small-en-v1.5`, `e5-small-v2`, `all-MiniLM-L6-v2`), a MiniLM cross-encoder, an NLI model for faithfulness, and a local LLM via Ollama. All are substitutions to verify.

## 7. Risks and mitigations

| Risk                                        | Mitigation                                                                                                               |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| Textbook licences block redistribution      | Download by script, never commit PDFs, record licences, fall back to openly licensed sources (d2l.ai, OCW, Distill)      |
| Equations break in PDF extraction           | Extract with math-aware tools where possible, store raw snapshots, and mark unverified equations instead of showing them |
| LLM-written summaries distort the source    | Store source chunk IDs on every summary, run the faithfulness check, and show the extractive fallback                    |
| Depth labels are noisy                      | Rules plus a hand-checked sample, report agreement, and let the student correct depth live                               |
| Prerequisite graph reflects one expert      | Cross-check with tables of contents, publish the graph, and invite instructor review                                     |
| Synthetic student logs overstate adaptivity | Label them synthetic everywhere and do not report them as evidence of learning gains                                     |
| Small CPU model gives weak transitions      | Template transitions as a fallback, a transition-quality rubric, and a cache of pre-generated text                       |
| False attribution                           | Citation per statement, manual audit of 20 paths, and a hard rule that unsourced text is not shown                       |
| Demo depends on network or LLM              | Pre-built index and summary cache, a local LLM fallback, and a recorded backup                                           |
| Learning gains are hard to prove            | Use proxies in the MVP (coverage, ordering, depth) and a real quiz study only in the full capstone                       |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                                                                                                                                                                                         |
| ----- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MVP   | A laptop demo turns a vague query into a cited, prerequisite-ordered, depth-calibrated study path. It shows RAPTOR depths, the math guardrail, SQL answers, and a live scoreboard against a keyword baseline with a business value metric.                                                                        |
| Full  | A student with a vague query ("teach me attention mechanisms") gets a coherent path across textbooks, papers and code, with each source attributed and each mathematical claim verified. The full evaluation (50+ queries, ablations, human rubric, student study) shows better quiz results than keyword search. |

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

Use these specialist roles for Curriculum Weaver:

1. **PLAN_AGENT:** baseline/goal/depth parsing, prerequisite planning, retrieval/synthesis, equation verification and open-research guardrail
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

## Queue-based production decision: Curriculum Weaver

### Queue assessment

**Recommended production choice:** RabbitMQ primary for source and summary jobs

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
    Work[Curriculum Weaver workload] --> Q1{Continuous high-volume event stream?}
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
