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
