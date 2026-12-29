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
