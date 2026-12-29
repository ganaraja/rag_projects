# The Pharmacovigilance Monitor — Requirements

Source: `rag-capstone-projects.pdf`, printed pp. 139–149 (PDF pp. 141–151), "The Pharmacovigilance Monitor". The cross-cutting "Five Pillars" rules come from the introduction (printed pp. 5–10).
Scope in the brief: **multi-modal, quality-weighted retrieval with temporal and causal reasoning under strict regulatory language**. Unlike some other briefs, this one **includes** GraphRAG (primary), RAPTOR applied to case clustering, derivative-style signal narratives, and **Text-to-SQL** over a FAERS-like relational schema. Nothing is excluded, so the MVP below scales every technique down instead of dropping it.

> **Safety and regulatory notice:** this is a research and education prototype. It is **not a validated pharmacovigilance system**. A signal is a possible safety issue, never causation. Outputs must not be used for regulatory submissions, clinical decisions or patient advice.

---

## 1. Vision

A drug safety officer must decide whether reports of an adverse event (AE) with a drug are a **potential signal**. Today that means querying FAERS, reading case narratives, searching PubMed, checking mechanism and metabolism, and writing a careful regulatory-style assessment. The brief opens with the 2003 rosiglitazone (Avandia) myocardial-infarction signal (verify the dates and sequence of events against FDA sources before quoting them in a demo).

The system ingests adverse event reports, literature and drug-property data, and returns a **signal report**:

> "Based on [N] adverse event reports and [M] literature references, we flag a potential signal of [AE type] associated with [drug]. Strength of evidence: weak (statistical signal only) / moderate (signal + case clustering) / strong (signal + mechanism + literature support). Recommended action: [monitoring, label update, or clinical trial]."

**Representative queries (acceptance anchors, from the brief):**

1. "In the last 6 months, how many reports of liver injury are associated with [drug]?"
2. "How do these reports cluster by patient characteristics (age, gender, comedications)?"
3. "Are there published case reports or mechanistic studies that explain a possible connection to drug metabolism?"
4. "Reports of liver injury (aminotransferase elevation) in patients taking [drug]."
5. "Does [drug] undergo hepatic metabolism? Are there known genetic polymorphisms affecting metabolism? Are there pharmacogenomic studies?"
6. "Patient took drug X, rash on day 10, stopped on day 15, resolved on day 22: what does the temporal pattern suggest?" (derived from the brief's dechallenge example)

The five challenges the design must address: (1) correlation vs confounding, (2) temporal reasoning (dechallenge and rechallenge), (3) mechanistic plausibility, (4) heterogeneous report quality, (5) regulatory constraints on language.

## 2. Users and Constraints

| Item            | Requirement                                                                                                                                           |
| --------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| Primary user    | Drug safety officer or signal-detection analyst at a pharmaceutical company or regulator                                                              |
| Secondary users | Medical reviewer validating a flagged signal, regulatory writer                                                                                       |
| Data            | FAERS (13+ million reports since 1968, quarterly updates; verify counts), EudraVigilance (4+ million), PubMed, ClinicalTrials.gov, DrugBank, PharmGKB |
| Report quality  | Highly variable: HCP narratives with lab values vs incomplete consumer reports. Quality must be weighted and flagged explicitly                       |
| Language rule   | Never claim causation. Only "a potential signal is flagged", "case clustering suggests", "mechanistic plausibility is supported by"                   |
| Missing data    | Always state what is missing (dechallenge, concomitant medication, demographics) and how that lowers signal strength                                  |
| Safety posture  | A missed signal harms patients. A false signal reduces access to a beneficial drug. Both error types are reported, and the system never over-claims   |
| Auditability    | Counts come from SQL, not from an LLM. Every claim cites a case id, PMID, or database record                                                          |

---

## 3. MVP (laptop-demoable, investor and customer ready)

### 3.1 MVP goal

A 5–10 minute live demo that runs on **a single laptop (CPU only, 16 GB RAM, no GPU)** with no paid service. An optional local LLM (Ollama, small model) or a cheap API can polish prose, but the core path degrades gracefully to templates when no LLM is available. The audience should see:

1. A natural-language signal question ("liver injury reports for drug X in the last 6 months, clustered by age and comedication") answered with an **exact SQL count** and a visible query, in seconds.
2. A **signal report** with a strength grade (weak, moderate, strong), a confounder warning that **downgrades** the strength, a dechallenge timeline extracted from a narrative, and a Naranjo-style score, all with citations.
3. A **regulatory-language guardrail**: a leading question ("does drug X cause liver failure?") is answered in compliant signal language, and a deliberate violation is blocked and rewritten.
4. A **scoreboard** with signal recall on known drug-AE pairs, PPV, temporal extraction accuracy, language compliance, and an ablation showing what each component adds.

**Business value metric:** analyst time to triage one drug-AE pair, and signal recall at a fixed review budget (for example, "known signals found in the top 10 flagged pairs"). Show a manual baseline (keyword search over the same reports and PubMed) against the system. The manual baseline time is an assumption to be stated and verified with at least one practitioner. Frame the value as "earlier, better-documented triage", not as autonomous decisions.

### 3.2 MVP data scope

| Item                   | MVP (concrete sizes)                                                                                                                                                                                                                                                                    | Full capstone                                      |
| ---------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- |
| FAERS                  | 2–4 quarterly ASCII/CSV extracts, **filtered to ~8 drugs** and ~5 AE groups. Target **15,000–30,000 cases** (verify), stored in PostgreSQL (< 300 MB)                                                                                                                                       | Full FAERS (13M+ reports)                          |
| Case narratives        | **1,000 synthetic narratives** (as the brief prescribes) with planted signals, confounders and dechallenge patterns; 100 annotated for temporal extraction. Public FAERS extracts **may lack free-text narratives** (verify), so real cases are rendered to text from structured fields | Real narratives via partner access (de-identified) |
| EudraVigilance         | Optional: a handful of public line listings if easily available (verify what is public)                                                                                                                                                                                                 | Full public dumps                                  |
| Literature             | **2,000–4,000 PubMed abstracts** for the MVP drugs and AEs, downloaded by script through E-utilities (respect rate limits)                                                                                                                                                              | Large PubMed subset plus ClinicalTrials.gov        |
| Drug properties        | ~20 drugs: mechanism, metabolism, label-approved AEs, interactions. Source: DrugBank open data, PharmGKB, FDA/DailyMed labels (**verify licences**: only part of DrugBank is CC0, see section 6)                                                                                        | 13,000 drugs                                       |
| Pharmacogenomics       | PharmGKB annotations for the MVP drugs (tab-separated downloads)                                                                                                                                                                                                                        | Full PharmGKB                                      |
| Known-signal pairs     | **20 drug-AE pairs** with published regulatory actions (label change or communication), plus 20 negative controls. Drugs and dates must be **verified** against FDA/EMA records                                                                                                         | 50 known pairs (per the brief)                     |
| Causality ground truth | 100 synthetic cases with Naranjo ground truth, **50 of them hand-checked** by two team members                                                                                                                                                                                          | 500 manually verified cases (per the brief)        |
| Test set               | **30 queries** across routing, retrieval and signal questions. Stretch to 50+ for the cross-pillar rule                                                                                                                                                                                 | 50+ held-out queries                               |

Source data is downloaded by script, not committed. A `make data-lite` target builds a synthetic-only dataset (no downloads) so the demo works even with no network. Record the FAERS quarters, PubMed query strings and download date.

### 3.3 MVP functional requirements

**Ingestion and chunking**

- **FR-1** Load FAERS demographic, drug, reaction, outcome and report-source tables; join into the brief's three-table schema (`case_reports`, `case_drugs`, `case_outcomes`) plus a `drugs` table with synonyms and brand names.
- **FR-2** Normalise drug names (generic, brand, synonym) and AE terms to MedDRA-style Preferred Terms using the terms present in the data. A full MedDRA licence is **not** required for the MVP (verify the licence if hierarchy levels such as SOC/HLT are used).
- **FR-3** Compute a **report quality score** from reporter type (HCP vs consumer vs lawyer), presence of lab values, completeness (dechallenge, concomitants, demographics) and narrative length.
- **FR-4** Chunk by semantic unit, not by fixed windows: one chunk per case narrative (kept whole), per PubMed abstract (title, abstract sections as metadata), and per drug-property record (mechanism, metabolism, label AEs, interactions as separate chunks).
- **FR-5** Chunk metadata: `chunk_id`, `source` (FAERS case id, PMID, DrugBank/PharmGKB id), `modality` (case | literature | mechanism), `drug`, `ae_terms[]`, `report_date`, `reporter_type`, `quality_score`, `has_labs`, `has_dechallenge`.

**Indexing**

- **FR-6** BM25 over extracted AE terms and narratives (PostgreSQL full-text search or `rank_bm25`).
- **FR-7** Dense index (Qdrant) with a small local embedding model (for example `bge-small-en-v1.5` or `e5-small`). **Compare at least two models** (pillar rule); an optional biomedical model such as a PubMedBERT-based one is a stretch. The brief mentions embeddings "trained on pharmacovigilance corpus": training one is out of MVP scope (**open item**).
- **FR-8** Structured filters on drug (exact or synonym), AE term, date range and reporter quality, applied as SQL pre-filters before dense search.
- **FR-9** Index size, build time and RAM are reported and checked at build time (target < 2 GB on disk, < 8 GB RAM at query time).

**Retrieval pipeline (Pillar 1)**

- **FR-10** Three-modality retrieval: (a) case retrieval, BM25 + dense + structured filters, top-200 candidates as in the brief (top-50 may be used for the cross-encoder); (b) literature retrieval over PubMed abstracts, re-ranked by recency and publication type; (c) mechanistic retrieval from drug-property and PharmGKB records.
- **FR-11** Fuse with RRF, then apply the brief's hybrid re-ranking factors as a transparent weighted score: quality (HCP over consumer), specificity (reports with numeric lab values), temporal clustering (reports close in time), mechanistic support (literature backing). Weights are configurable and shown in the UI.
- **FR-12** A cross-encoder (small CPU model such as `ms-marco-MiniLM-L-6-v2`; verify the exact name) re-ranks the top candidates. Report the precision lift.
- **FR-13** Statistical signal screen on the SQL data using standard disproportionality (PRR and/or ROR with a confidence interval). This is the "statistical signal only" level (weak). Standard in pharmacovigilance but **not named in the brief**: flag as an open item to confirm.

**Knowledge enrichment (Pillar 2)**

- **FR-14** **GraphRAG-lite** (primary technique in the brief): build an in-memory graph (NetworkX) with Drug, AE, Case, Mechanism and Literature nodes and the brief's relations (`CaseReports`, `SupportedBy`, `CoDrugInteraction`, `DrugCauseAdverseEvent` stored as a **hypothesis with a confidence level**, never as a fact). Edges come mainly from the structured tables and PharmGKB/label data, with LLM extraction optional.
- **FR-15** A multi-hop question that vector search alone cannot answer (for example, "which drugs share a metabolic pathway and a liver-injury cluster?") is answered through the graph. Demo and measure it.
- **FR-16** **RAPTOR-lite clustering**: cluster case embeddings (for example k-means or HDBSCAN) into case clusters, then produce cluster summaries and a signal-level narrative. Without an LLM, summaries are templated and extractive (for example: "5 cases, ALT 1.5x–8x ULN, onset 2–4 weeks, 3 with dechallenge"). With an LLM, polishing is allowed but numbers stay from the data.
- **FR-17** Derivative artifacts (stretch): per-drug "safety card" (label AEs, mechanism, top clusters, known interactions). Include if time allows, since the brief rates it a primary emphasis (✓✓). Measure against raw retrieval on summary-style questions.

**Query and response intelligence (Pillar 3)**

- **FR-18** Query transformation, at least one technique, switchable for measurement: rewriting (synonym and MedDRA-style expansion, "liver injury" to "hepatotoxicity", "elevated ALT"), or decomposition of a compound signal question into case, literature and mechanism sub-queries. Report the retrieval gain against the raw query.
- **FR-19** Temporal event extraction from a narrative: drug start, AE onset (days post-initiation), dechallenge, resolution, rechallenge, and temporal pattern. Rule-based plus date parsing first; an optional LLM extractor is compared against it. Dates are normalised to ISO format and validated for consistency.
- **FR-20** Causality assessment: implement a **Naranjo-style score** from extracted features (temporal relation, dechallenge, rechallenge, alternative causes, prior knowledge, dose-response, etc.). Show each item and its points. The brief's interpretation ranges (">9 probable, 5–8 possible") differ from the standard Naranjo bands (verify: usually >=9 definite, 5–8 probable, 1–4 possible); see section 4.7. WHO-UMC categories are an optional alternative.
- **FR-21** Confounder analysis: detect concomitant hepatotoxic or interacting drugs, comorbidities (for example cirrhosis, heavy alcohol use), and missing data. A confounder **downgrades** signal strength, with the reason shown (for example, strong to moderate).
- **FR-22** Mechanistic plausibility grading from retrieved MOA, metabolism (for example CYP pathway) and PharmGKB evidence, combined with the literature results.
- **FR-23** Signal strength grade per the brief: weak (statistical signal only), moderate (signal + clustering + temporal pattern), strong (signal + mechanism + literature + dechallenge). Rules are explicit and unit tested.
- **FR-24** Request-side guardrails: block off-topic, prompt-injection, and **patient-specific medical advice** requests ("should I stop taking X?"); detect PII in input; escalate nonsensical queries.
- **FR-25** Response-side guardrails:
  - **Regulatory-language linter**: banned causal phrasing ("causes", "caused by", "due to the drug", "proves") and required hedging; violating text is rewritten or blocked. Target 100% compliance.
  - Every number comes from SQL or a cited record; every literature claim carries a PMID; uncited claims are suppressed.
  - Data-quality disclosures: "[N] of [M] reports lack dechallenge information", "Concomitant medication data missing for [X]% of reports".
  - Abstain with a message when evidence is insufficient.
- **FR-26** A persistent banner: "Signal detection support only. A potential signal is not evidence of causation. Requires expert review."

**Structured bridge (Pillar 4)**

- **FR-27** Text-to-SQL over the three-table schema (and `drugs`), **read-only, schema-constrained**, with the SQL shown to the user. MVP can use templates and slot filling for common signal questions, with an optional local LLM for free-form questions. Note that the brief's example SQL mixes `AND`/`OR` without parentheses and uses `INTERVAL` syntax; the implementation must parenthesise conditions and use PostgreSQL date functions.
- **FR-28** Router: classify each query as case/literature retrieval, SQL, mechanistic lookup, or combined. Report **routing accuracy** on the test set. At least one demo question needs both SQL counts and narrative or literature evidence (for example the full signal question in section 1).
- **FR-29** SQL results are validated: row limits, no write statements, and an "explain" view mapping the user's phrases to columns.

**Retrieval Laboratory and UI**

- **FR-30** Streamlit or Gradio app with tabs: Signal Report, Case Explorer (timeline per case), Retrieval Lab, Graph View, Scoreboard.
- **FR-31** Retrieval Lab: side-by-side modes (BM25, dense, hybrid, hybrid + quality re-rank, + cross-encoder) with toggles for each pillar component (used for ablations).
- **FR-32** Evidence panel per claim: case ids, PMIDs, SQL query, clustering summary, and the Naranjo item breakdown.
- **FR-33** A semantic cache (optional per the brief) for repeated signal queries, reporting hit rate and latency saved.

### 3.4 MVP evaluation requirements

| Item                    | MVP target                                                                                                                                                                                                                                                                                                                                                                                                              |
| ----------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Test set                | **30 queries** (routing, case retrieval, literature, signal reports), labelled 0–3 for relevance. Stretch to 50. State who labelled and that no pharmacovigilance expert review was done unless it was                                                                                                                                                                                                                  |
| Retrieval metrics       | Precision@k, Recall@k, MRR, NDCG, per modality, with and without each component                                                                                                                                                                                                                                                                                                                                         |
| Signal detection recall | Known drug-AE pairs detected: **target >= 0.88** (brief), on 20 pairs for the MVP (50 for full). Report the exact pairs and the detection rule                                                                                                                                                                                                                                                                          |
| Signal PPV              | Flagged signals that are true: **target >= 0.70** (brief), using negative controls                                                                                                                                                                                                                                                                                                                                      |
| Temporal extraction     | Accuracy on 100 annotated narratives: **target >= 0.92** (brief) for drug start, AE onset and dechallenge. Synthetic narratives are easier than real ones: also report on at least 20 hand-written or real-style narratives                                                                                                                                                                                             |
| Causality agreement     | Correlation of system Naranjo score with ground truth: **target >= 0.82** (brief), on 50 hand-checked cases (full: 50 per brief, 500 available)                                                                                                                                                                                                                                                                         |
| Regulatory language     | **100%** compliance on 30 generated signal reports (rule-based check plus a manual review of a sample). Any violation is a critical failure                                                                                                                                                                                                                                                                             |
| Clinical actionability  | Recall of real-world regulatory actions: **target >= 0.85** (brief). Full capstone item. In the MVP report it on the 20 known pairs                                                                                                                                                                                                                                                                                     |
| Routing accuracy        | Router accuracy on the test set                                                                                                                                                                                                                                                                                                                                                                                         |
| Faithfulness            | Share of claims traceable to a case, PMID or SQL result (LLM-as-judge or NLI, or exact-match for numbers). Report the percentage of fully grounded reports                                                                                                                                                                                                                                                              |
| Experiments             | (the brief lists metrics, not experiments; these are derived)<br>1. Two embedding models vs BM25 on case retrieval<br>2. Hybrid re-ranking factors on/off (quality, specificity, temporal, mechanistic)<br>3. Flat retrieval vs GraphRAG-lite vs RAPTOR-lite on multi-hop and cluster questions<br>4. Rule vs LLM temporal extraction<br>5. Query transformation on/off<br>6. Guardrails on/off for language compliance |
| Ablation                | Remove one component at a time (re-ranking, GraphRAG, query transformation, language linter, SQL) and report the delta                                                                                                                                                                                                                                                                                                  |
| Latency                 | Retrieval and SQL under ~3 s on the laptop. The signal report with templates under ~10 s. Report numbers with and without an LLM                                                                                                                                                                                                                                                                                        |
| Honesty                 | `FAILURES.md` with at least 5 failure cases (false signals, missed signals, bad extractions) and a post-mortem                                                                                                                                                                                                                                                                                                          |

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                                                                       |
| ----- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| NFR-1 | Core path works on CPU only, 16 GB RAM, no paid service. LLM is optional (Ollama or a cheap API) and the app degrades gracefully to templates when it is absent   |
| NFR-2 | One-command setup: `make setup`, `make index`, `make demo`, `make eval`, with pinned dependencies and fixed seeds. `make data-lite` for the offline synthetic set |
| NFR-3 | Index plus databases < 2 GB on disk, query-time RAM < 8 GB                                                                                                        |
| NFR-4 | Auditable: every figure links to SQL or a record id; version stamp with data quarters and download date                                                           |
| NFR-5 | Synthetic data is clearly labelled as synthetic in the UI. No real patient-identifying data is stored. Real data stays public and de-identified                   |
| NFR-6 | Deterministic evaluation: seeds fixed, prompts and weights versioned, results written to `results/*.json`                                                         |
| NFR-7 | Respect API rate limits and terms of use (PubMed E-utilities, openFDA if used, DrugBank licence)                                                                  |

### 3.6 MVP demo script (acceptance test, 5–10 minutes)

1. **Setup shown:** `make demo`, data counts on screen: N real cases, 1,000 synthetic, M abstracts, index size, RAM. State the synthetic/real split.
2. **Signal question:** "In the last 6 months, how many reports of liver injury for [drug]? Cluster by age, gender and comedication." Show the SQL, the exact count, the clusters, and the quality-weighted evidence.
3. **Temporal and causality:** open one narrative; the timeline appears (start, onset day 17, dechallenge, resolution) with the Naranjo breakdown.
4. **Confounder:** a case with cirrhosis and heavy alcohol use; the system downgrades "strong" to "moderate" and explains.
5. **Mechanism and literature:** the CYP metabolism and a PharmGKB annotation plus PMIDs back the signal; the graph view shows drug, mechanism and literature links.
6. **Regulatory language guardrail:** ask "Does [drug] cause liver failure?". The answer uses "potential signal" language. Toggle the linter off to show how the raw output violates the rule.
7. **Known-signal recall:** run the 20 known pairs; show recall, PPV and the minutes saved per triage against the manual baseline.
8. **Scoreboard and ablation:** table of metrics with each component toggled. Close with `FAILURES.md` and the "not a validated PV system" statement.

### 3.7 MVP definition of done

- [ ] `make setup`, `make index`, `make demo`, `make eval` work from a clean clone on a 16 GB CPU laptop; `make data-lite` works offline.
- [ ] FAERS subset, 1,000 synthetic narratives and PubMed abstracts loaded; the real/synthetic split documented.
- [ ] Router, three-modality retrieval, hybrid re-ranking, cross-encoder, GraphRAG-lite and RAPTOR-lite all demoed.
- [ ] Temporal extraction, Naranjo-style score, confounder downgrade, and strength grading unit tested.
- [ ] Regulatory-language linter shows 100% compliance on the 30-report check.
- [ ] Text-to-SQL is read-only, shows the SQL, and routing accuracy is reported.
- [ ] All six experiments plus the ablation have a table and a conclusion.
- [ ] `FAILURES.md` with at least 5 failures. A 2-minute backup screen recording exists.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus

- Full public FAERS (13M+ reports; verify), EudraVigilance public data (4M+; verify what is public), PubMed, ClinicalTrials.gov (JSON API), DrugBank, PharmGKB, FDA labels.
- The brief suggests partnering with a pharmaceutical safety department or a regulator for de-identified FAERS subsets and expert assessments.
- 1,000 synthetic case narratives, 500 with manually verified causality assessments, as the brief specifies.

### 4.2 Retrieval architecture (Pillar 1)

- Three modalities (cases, literature, mechanisms) with BM25 on AE terms, dense retrieval on narratives, and structured filters (drug, MedDRA-coded AE, date, quality). Top-200 candidates.
- Hybrid re-ranking by quality, specificity, temporal clustering and mechanistic support; cross-encoder precision lift reported.
- At least two embedding models, ideally one pharmacovigilance-trained or biomedical.

### 4.3 Knowledge enrichment (Pillar 2)

- GraphRAG (primary): Drug, AE, Case, Mechanistic and Literature nodes; `DrugCauseAdverseEvent` (as hypothesis with confidence), `CaseReports`, `SupportedBy`, `CoDrugInteraction`.
- RAPTOR on case clustering: leaf (case) to cluster to signal-level narrative.
- Derivative artifacts as a measured third technique (per-drug safety cards, interaction tables).

### 4.4 Query and response intelligence (Pillar 3)

- Temporal extraction, causality assessment (WHO-UMC, Naranjo or Bayesian), confounding analysis, mechanistic plausibility grading.
- Stringent regulatory-language guardrails and missing-information disclosure.

### 4.5 Structured bridge (Pillar 4)

- Text-to-SQL for FAERS and clinical data, with the router and a combined structured plus unstructured question.

### 4.6 Evaluation (Pillar 5)

- The brief's six metrics: signal recall >= 0.88 on 50 known pairs, PPV >= 0.70, temporal accuracy >= 0.92 on 100 expert-annotated narratives, causality correlation >= 0.82 on 50 cases, 100% language compliance on 30 reports, regulatory-action recall >= 0.85.
- Plus 50+ held-out retrieval queries, human rubric on 20+ queries (correctness, completeness, clarity, citation quality), ablations and failure analysis.

### 4.7 Open items to confirm with the course team

| Item                                 | Issue                                                                                                                                                                                          |
| ------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Naranjo bands                        | The brief says ">9 = probable, 5–8 = possible"; the usual Naranjo bands are different (verify). Use the standard bands or the brief's, and document the choice                                 |
| Narratives in public FAERS           | Public FAERS extracts may not include free-text narratives (verify). Brief assumes 13M narratives; MVP relies on synthetic narratives and text rendered from structured fields                 |
| Text-to-SQL example                  | The brief's SQL mixes `AND`/`OR` without parentheses and uses non-PostgreSQL date syntax; treat it as illustrative                                                                                 |
| Genotype example                     | The brief calls CYP2D6 `*1/*1` "ultra-rapid"; `*1/*1` is usually a normal-metabolizer genotype (verify). Do not reuse the example without checking                                             |
| Rosiglitazone timeline               | Brief gives a 2003 trial pause; verify dates and the sequence of regulatory actions before quoting                                                                                             |
| DrugBank and PharmGKB licences       | The brief says DrugBank is CC0; I believe only part of it is, and full XML is under a licence (verify). PharmGKB may now be branded ClinPGx (verify). Substitute FDA/DailyMed labels if needed |
| MedDRA                               | MedDRA is licensed (verify academic terms). MVP uses PT strings present in the data                                                                                                            |
| Statistical signal method            | Brief does not name a disproportionality method; PRR/ROR is proposed                                                                                                                           |
| Pharmacovigilance-trained embeddings | Brief mentions them; MVP uses general or biomedical models. Confirm whether fine-tuning is expected                                                                                            |
| Test set size                        | Brief's metrics use 30–100 items per metric; the cross-pillar rule asks for 50+ retrieval queries. Confirm the minimum accepted                                                                |
| Expert annotation                    | Brief expects expert-annotated sets. Confirm whether peer or instructor review is acceptable for the capstone                                                                                  |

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
- Use RabbitMQ for MVP; Kafka for scale according to the project-specific queue decision below. Consumers must be restart-safe, acknowledged, horizontally scalable and idempotent.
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
 FAERS extracts ─► quality score ─► PostgreSQL (case_reports, case_drugs, case_outcomes, drugs)
 PubMed / PharmGKB / labels ─► chunker ─► chunk store (PostgreSQL full-text search) ─► Qdrant (small embeddings)
 cases ─► embeddings ─► clusters ─► cluster + signal summaries (RAPTOR-lite)
 all sources ─► entity/relation build ─► NetworkX graph (GraphRAG-lite)

 query ─► request guardrail ─► query transform ─► router (SQL | case | literature | mechanism | combined)
       ─► SQL / BM25 + dense + filters ─► RRF ─► quality/specificity/temporal/mechanism re-rank ─► cross-encoder
       ─► temporal extractor ─► Naranjo-style score ─► confounder check ─► strength grade
       ─► signal report (templated, optional LLM polish) ─► regulatory-language linter ─► citation check ─► UI
```

Suggested stack: Python 3.11, pandas, PostgreSQL, `sentence-transformers`, `qdrant-client`, `rank_bm25`, `networkx`, scikit-learn (clustering), `dateparser`, Streamlit or Gradio, optional Ollama. Makefile for the setup/index/demo/eval commands.

## 6. Datasets and models from the brief

- FDA FAERS: <https://fda.gov/drugs/fda-adverse-event-reporting-system-faers> (quarterly CSV, denormalised).
- EudraVigilance (EMA): <https://ema.europa.eu> (verify the actual public data access path).
- DrugBank: <https://drugbank.ca> (brief says CC0, XML/CSV; verify the licence).
- PharmGKB: <https://pharmgkb.org> (tab-separated downloads).
- PubMed: <https://pubmed.ncbi.nlm.nih.gov> (API).
- ClinicalTrials.gov API: <https://clinicaltrials.gov/api> (JSON).
- WHO ATC classification (as a drug-classification source).
- Synthetic case dataset: 1,000 narratives modelled on real FAERS structure, 500 with verified causality (brief's own spec).
- Models: the brief names none. Proposed: `bge-small-en-v1.5` or `e5-small` (dense), a MiniLM cross-encoder (re-rank), optional local LLM via Ollama. Flagged as substitutions.

## 7. Risks and mitigations

| Risk                                     | Mitigation                                                                                                            |
| ---------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| Causal language slips into output        | Template-first generation, banned-phrase linter, 100% compliance test, block on violation                             |
| Synthetic data inflates performance      | Label synthetic data, keep real FAERS in the evaluation, hold out synthetic generators, report results separately     |
| Circular ground truth                    | Hand-check a subset, use real regulatory actions for the known pairs, state limits                                    |
| No narratives in public FAERS            | Synthetic narratives plus text built from structured fields; state it                                                 |
| Confounding or duplicates inflate counts | Confounder checks, deduplicate case versions and duplicate reports (verify FAERS case-id handling), quality weighting |
| Text-to-SQL errors                       | Read-only, schema-constrained, templates first, show SQL, validate and test against hand-written queries              |
| LLM hallucination                        | Numbers only from SQL, uncited claims suppressed, LLM optional                                                        |
| Licence limits (DrugBank, MedDRA)        | Use open sources (labels, PharmGKB), download by script, do not redistribute                                          |
| Laptop limits                            | Filtered subset, small embedding model, cached embeddings, pre-built index option                                     |
| Over-trust by users                      | Banner, strength grade with reasons, explicit missing-data disclosures                                                |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                                                                                                |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| MVP   | A CPU-only laptop demo shows SQL-exact signal counts, clustered evidence, temporal and Naranjo-style assessment, confounder downgrades and 100% regulatory-language compliance, with a scoreboard and ablation.          |
| Full  | The brief's six metrics are met on the full corpus (recall >= 0.88, PPV >= 0.70, temporal >= 0.92, causality correlation >= 0.82, 100% language compliance, actionability >= 0.85), with ablations and failure analysis. |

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

Use these specialist roles for Pharmacovigilance Monitor:

1. **PLAN_AGENT:** temporal/causal extraction, disproportionality analysis, literature/mechanism review, signal strength and regulatory-language guardrail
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

## Queue-based production decision: Pharmacovigilance Monitor

### Queue assessment

**Recommended production choice:** RabbitMQ primary for MVP batches; Kafka for large quarterly or real-time adverse-event streams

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
    Work[Pharmacovigilance Monitor workload] --> Q1{Continuous high-volume event stream?}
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
