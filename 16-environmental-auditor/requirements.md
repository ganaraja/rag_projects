# The Environmental Auditor — Requirements

Source: `rag-capstone-projects.pdf`, printed pp. 184–198 (PDF pp. 185–200), "The Environmental Auditor".
Scope in the brief: **multi-level regulatory compliance (federal, state, local, permit-specific) with temporal versioning**. The brief **includes** all four advanced techniques: **GraphRAG** (regulation / pollutant / facility / permit / agency / temporal-version graph), **RAPTOR** summaries (rule, facility and temporal level), **derivative artifacts** (compliance checklist, timeline, change summary, risk register) and **Text-to-SQL** (facilities, permits, regulations, versions, requirements, violations). Nothing is excluded. Table 1 of the brief rates GraphRAG, derivative artifacts and Text-to-SQL as primary emphasis, and RAPTOR, query transformation and semantic cache as required but secondary.

> **Legal notice:** this is a research and education prototype. It is **not legal advice**, and it must never be presented as a substitute for a compliance professional, the regulatory text or counsel. Facility data used in the MVP is partly synthetic (see 3.2).

---

## 1. Vision

An environmental consultancy or in-house compliance team serves about 50 industrial facilities in the Ohio River Valley (West Virginia, Ohio, Pennsylvania, Kentucky; 320 miles of chemical plants, coal power and steel mills). Each facility is subject to five layers of rules:

1. federal baseline rules (Clean Air Act, RCRA, CERCLA, Clean Water Act),
2. state implementations, which may be stricter (WVDEP, Ohio EPA, Pennsylvania DEP, Kentucky DEP),
3. local attainment plans and ordinances,
4. facility-specific permit conditions (Title V air, NPDES water, RCRA),
5. enforcement actions and consent decrees.

Rules change, reference each other and carry effective dates. A missed deadline or requirement can cost roughly **$10,000–$50,000 per day** for air violations (figure from the brief; verify). The system ingests regulations, permits and inspection history, works out which requirements apply to a given facility **as of a given date**, extracts deadlines and thresholds, and shows **what changed** between years.

**Representative queries (acceptance anchors):**

1. "For our chemical facility in Huntington, what are all applicable air quality reporting requirements in 2025? What changed from 2024?"
2. "What are all air quality compliance requirements for our PVC plant in Huntington, WV in 2025?"
3. "What do we need to do to comply with air quality rules for our Huntington facility?" (the system must ask or infer the industry, per the brief)
4. "Which of our facilities in Ohio are subject to the new NOx NAAQS rule (effective 2025)?"
5. "For our Huntington facility, what are the 10 most urgent compliance deadlines in the next 90 days?"
6. "What changed in 2025 for our Huntington facility?" (the brief's success-criteria query)

## 2. Users and Constraints

| Item               | Requirement                                                                                                                                  |
| ------------------ | -------------------------------------------------------------------------------------------------------------------------------------------- |
| Primary user       | Compliance officer or environmental consultant managing many facilities                                                                      |
| Load               | Dozens of facilities, thousands of dynamic requirements; most queries are per-facility                                                       |
| Time awareness     | Every answer is relative to an **as-of date** and a comparison year. The as-of date is an explicit parameter, never the hidden system clock  |
| Legal risk         | Missing a requirement or a deadline is the worst error. **Recall of applicable requirements and deadline accuracy outrank fluency**          |
| Data heterogeneity | Federal XML/PDF, state sites with no common API, permits and inspection reports as unstructured PDF, ECHO and TRI as tabular data            |
| Hierarchy          | Applicability needs graph traversal (permit references rule, rule references rule; is the county non-attainment?)                            |
| Permit specificity | Permit conditions can override regulatory defaults (e.g. an alternative monitoring method). Generic rules are not enough                     |
| Safety posture     | Separate mandatory requirements from advisory guidance, flag uncertainty, and recommend counsel for permit-specific or enforcement questions |

---

## 3. MVP (laptop-demoable, investor and customer ready)

### 3.1 MVP goal

A 5–10 minute live demo on **one laptop (CPU only, 16 GB RAM, no GPU, no paid service)**. A local LLM through Ollama (a 3B–8B quantised model) or a cheap hosted API is optional. Without it, the system degrades gracefully: templated, evidence-only answers, rule-based query parsing and a template-based Text-to-SQL.

The audience should see these five things:

1. A single question about a Huntington PVC plant returns a **complete, dated compliance checklist** (federal + state + permit-specific) in seconds, every line with a CFR or state citation and effective date.
2. A **"what changed 2024 vs 2025"** view shows additions, removals and threshold changes, driven by the temporal version store and not by keyword matching.
3. An **obligation graph** shows why a rule applies (facility, permit, rule, referenced rule), so the answer is explainable.
4. A **deadline timeline** for the next 90 days comes from SQL, and the answer includes a calendar (`.ics`) export.
5. A **live scoreboard** compares a naive RAG baseline with the full pipeline on requirement recall, deadline accuracy and change detection, with a **business value** figure (see 3.4).

### 3.2 MVP data scope

| Item                 | MVP                                                                                                                                                                                                                                                           | Full capstone                                                               |
| -------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| Federal regulations  | **40 CFR** subset: Part 50 (NAAQS), Part 70 (Title V), selected Part 60 and Part 63 subparts for chemical, power and steel sources, Part 98 (GHGRP), a few Part 271 and RCRA sections. About **250–400 CFR sections (~30–50 MB text)**, one chunk per section | Parts 50, 60, 63, 70, 271 in full, plus water parts                         |
| Versions             | **2 versions (2024 and 2025 as-of) for 15–25 regulations**. Real eCFR historical versions where a real change exists. The rest are labelled **synthetic** change fixtures (see open items)                                                                    | Full version history, proposed rules, 6 months of Federal Register tracking |
| Federal Register     | 30–60 notices/proposed rules relevant to the benchmark facilities                                                                                                                                                                                             | A year or more of EPA rulemaking                                            |
| State rules          | WV and Ohio air-quality rule excerpts (~50–100 sections)                                                                                                                                                                                                      | WV, OH, PA and KY air, water and waste rules                                |
| Local                | 2–3 synthetic or real attainment/non-attainment designations and one municipal ordinance                                                                                                                                                                      | City and county codes                                                       |
| Facilities           | **ECHO** data for WV and Ohio, filtered by NAICS (chemical manufacturing, power generation, steel): **200–300 facilities** in PostgreSQL                                                                                                                          | 500–1,000 facilities                                                        |
| Benchmark facilities | **6 facilities** (2 chemical/PVC, 2 coal power, 1 steel, 1 oil and gas), with permits and a hand-built ground-truth checklist                                                                                                                                 | 10 facilities, audited with consultants                                     |
| Permits              | 6 Title V / NPDES permit documents. Real WVDEP or Ohio EPA PDFs where available, otherwise **synthetic permits** with realistic conditions (including an alternative-monitoring override)                                                                     | All permits for the benchmark set                                           |
| Violations           | ECHO violation and penalty history for the benchmark facilities                                                                                                                                                                                               | Wider ECHO set for validation                                               |
| Test set             | **40 queries** (stretch to 50) with gold requirement lists                                                                                                                                                                                                    | 50+ held-out queries plus change tracking                                   |

Source documents are downloaded by script and cached under `data/`. They are not committed. Federal material is public domain. State PDFs and ECHO data should still be checked for terms of use. **Record the retrieval date and the as-of date of every snapshot.** Ship a small pinned **offline snapshot** (`make fetch-snapshot`) so the demo does not depend on live government sites. Open item: the course team should confirm whether synthetic permits and change fixtures are acceptable for the MVP.

### 3.3 MVP functional requirements

**Ingestion and structuring**

- **FR-1** Ingest CFR sections (eCFR / govinfo XML), Federal Register notices and state-rule PDFs/HTML. Preserve the hierarchy (title, part, subpart, section) and citations.
- **FR-2** Extract a structured record per requirement: requirement text, applicability criteria (e.g. "annual emissions >= 25 tpy"), deadline pattern (e.g. "annually by March 31", "event-triggered"), numeric thresholds and standards, exceptions and variances, reporting format. Extraction is rule-based and regex-first, with an optional LLM pass. Hand-correct the 6 benchmark facilities.
- **FR-3** Build the PostgreSQL temporal store from the brief:
  - `regulations(reg_id, title, cfr_section, category, federal_or_state, effective_date, sunset_date, current_version_id)`
  - `regulation_versions(version_id, reg_id, version_number, effective_date, sunset_date, full_text, summary, changes_from_prior, applicability_criteria)`
  - `requirements(requirement_id, version_id, requirement_text, applicability_criteria, deadline_type, deadline_date_pattern, reporting_format)`
  - `facilities(facility_id, name, state, county, lat, lon, naics_code, industry_description, ownership)`
  - `permits(permit_id, facility_id, permit_type, issuing_agency, effective_date, expiry_date, conditions_text)`
  - `compliance_status`, `violations`, plus the link tables the brief's SQL needs but never defines (`permit_regulation_links`, `nonattainment_areas`).
  - A new version **inserts a row and moves `current_version_id`**. Old and new versions are linked by a `supersedes` relation.
- **FR-4** Parse permits into conditions. Detect and tag **overrides** of regulatory defaults (e.g. an alternative monitoring method) so the checklist uses the permit condition.

**Chunking**

- **FR-5** Chunk by legal structure: **one CFR / state-code section = one chunk**. Long sections are split at paragraph levels `(a)`, `(1)`, `(i)` while keeping the parent citation. Permits are chunked by condition. Fixed-size windows are only a baseline for the comparison.
- **FR-6** Chunk metadata follows the brief: `chunk_id`, `reg_id`, `version_id`, citation, `effective_date`, `sunset_date`, `requirement_type` (reporting | monitoring | standard | exemption), `applicability_criteria`, `pollutants[]`, `jurisdiction` and `doc_type` (rule | guidance | permit | notice).

**Indexing**

- **FR-7** BM25 index (PostgreSQL full-text search or `rank_bm25`) over rule text and citations (e.g. "63.1487", "Part 70").
- **FR-8** Dense index in Qdrant with a CPU-sized model. Compare **two** models: `bge-small-en-v1.5` (384-d) and `e5-small-v2` (384-d). The brief asks for a domain-trained embedding; fine-tuning is out of MVP scope (substitution, flagged).
- **FR-9** A reproducible build (`make index`) with fixed seeds. It reports index sizes, build time and RAM.

**Knowledge enrichment**

- **FR-10** **GraphRAG (primary).** Build the entity graph in NetworkX with node types regulation (versioned), pollutant, facility, permit, agency and temporal version. Edge types: `implements`, `references`, `supersedes`, `regulates`/`controlled-by`, `operates`, `holds-permit`, `requires`, `references-regulation`, `released-by`. Edges come from CFR cross-reference regexes ("see § 63.xxx"), the structured tables and a pollutant dictionary. An optional LLM pass adds the remaining relations.
- **FR-11** Derive from the graph: **obligation clusters** (transitive closure facility -> permit -> rule -> referenced rule) and **temporal paths** (compliant with X until a date, must move to Y by a date).
- **FR-12** **RAPTOR-lite.** Rule-level summaries (~100 words, plain language), facility-level summaries by category (air, water, waste, reporting) and temporal change summaries, built bottom-up from clustered chunks. Use a local LLM if available. Otherwise use extractive summaries, flagged as such.
- **FR-13** **Derivative artifacts**, generated from the structured data: compliance checklist (requirement, deadline, responsible party, status), 12-month timeline, change summary (2024 vs 2025: additions, removals, modifications) and risk register. Artifacts are indexed and can be queried.

**Retrieval pipeline**

- **FR-14** Router: classify each query as **document**, **structured (SQL)**, **graph** or **combined** (rule-based first, an optional small LLM). Report routing accuracy.
- **FR-15** Query-time cascade, as in the brief:
  1. **Retrieve:** BM25 + dense over rules matching the facility's industry and pollutants, fused with RRF.
  2. **Applicability filter:** SQL constraints (facility size, major-source status, location, non-attainment status, permit references) plus graph closure.
  3. **Temporal filter:** keep only rules with `effective_date <= as_of < sunset_date`. For "what changed" queries, keep **both** versions.
  4. **Re-rank:** a CPU cross-encoder (e.g. `ms-marco-MiniLM-L-6-v2`) combined with an applicability score and deadline urgency.
- **FR-16** Retrieval is **recall-oriented for requirements**. When retrieval confidence is low, the system lists "possibly applicable, needs review" items instead of silently dropping them.

**Query and response intelligence**

- **FR-17** Query transformation: parse the natural language into `{facility, location, industry, regulatory domain, temporal scope, query type}` (obligation list, change report, deadline list, applicability check). Ask for missing industry/year instead of guessing. Switchable for measurement. A second technique (decomposition or HyDE) is optional.
- **FR-18** Request-side guardrails: block off-topic, adversarial and prompt-injection queries, and requests to evade or falsify reporting. Detect when a question asks for legal advice or an enforcement strategy and answer with the counsel recommendation.
- **FR-19** Grounded answer, built from retrieved evidence. Every requirement shows its **CFR/state citation and effective date** in the brief's style ("... annual VOC emissions inventory due by March 31 (40 CFR Part 63, Subpart ..., Section ..., effective ...)"). Changes show the previous value ("previously 25 tpy").
- **FR-20** Response-side guardrails:
  - Every date, threshold and deadline shown must **match a row in the structured store**. Otherwise suppress it and show "not verified".
  - Distinguish **requirement** (mandatory) from **guidance** (advisory) and label each.
  - Flag uncertainty (e.g. proposed rule, not yet final; applicability unclear) and recommend counsel for permit-specific questions.
  - Redact personal names and contact details found in permits (PII).
  - Abstain with an escalation message when evidence is insufficient.
- **FR-21** Optional **semantic cache** (brief marks it as encouraged). Report hit rate and latency saved on a repeated-query set.
- **FR-22** Persistent banner: "Decision support only. Verify against the regulation and your permit. Not legal advice".

**Text-to-SQL and structured bridge**

- **FR-23** Natural-language-to-SQL over the schema in FR-3, using **PostgreSQL-compatible SQL** (the brief's examples use MySQL-style `CURDATE`/`DATEDIFF` and an undefined `NEXT_DATE`. Replace them with a deadline-expansion helper that turns patterns such as "annual by March 31" into the next date). Read-only connection, schema allow-list and SQL validation before execution. Template-based generation is the offline default, optional LLM generation otherwise.
- **FR-24** At least **3 questions that need both** structured and document retrieval, e.g. query 1 in the vision (SQL for applicability and dates, text for the requirement wording).

**Retrieval Laboratory and UI**

- **FR-25** Streamlit or Gradio app with: question box, as-of and comparison-year selectors, facility selector, answer with citations, checklist, timeline, change view, graph view and an evidence panel.
- **FR-26** Retrieval modes side by side: BM25, dense, hybrid, + SQL applicability, + temporal filter, + graph closure, + re-rank. The "naive RAG" baseline (fixed chunks, dense only, no temporal logic) is always one click away.
- **FR-27** Scoreboard tab showing live metrics (3.4), the ablation chart and the business-value panel.

### 3.4 MVP evaluation requirements

| Item                     | MVP target                                                                                                                                                                                                                                                                                                                                                                                                                  |
| ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Test set                 | **40 queries** (stretch to 50, as the cross-pillar rule requires). Mix: obligation lists, change reports, deadline lists, applicability checks, big-picture questions, structured-only, and combined                                                                                                                                                                                                                        |
| Gold standard            | Hand-built checklist for the **6 benchmark facilities**. State clearly that no professional consultant reviewed it, if that is the case. ECHO violation cases serve as a validity check (a cited rule should have been identified as applicable)                                                                                                                                                                            |
| Requirement completeness | **Recall** of applicable requirements vs the gold checklist (brief target: 100%; report the actual figure and every miss)                                                                                                                                                                                                                                                                                                   |
| Requirement precision    | Share of listed requirements that truly apply, audited on 20–30 items (brief target: 95%; the brief's text is truncated, verify)                                                                                                                                                                                                                                                                                            |
| Temporal accuracy        | Share of deadlines and effective dates that match the regulation or permit (brief target: 100%)                                                                                                                                                                                                                                                                                                                             |
| Change detection         | Of the known 2024 -> 2025 changes, the share detected with the right affected facilities (brief target: 100%)                                                                                                                                                                                                                                                                                                               |
| Retrieval metrics        | Precision@k, Recall@k, MRR, NDCG on the test set                                                                                                                                                                                                                                                                                                                                                                            |
| Routing accuracy         | Router accuracy across document / SQL / graph / combined on labelled queries                                                                                                                                                                                                                                                                                                                                                |
| Experiments              | 1. Chunking: fixed-500 vs CFR-section vs paragraph-level<br>2. Embedding comparison: bge-small vs e5-small, BM25 vs dense vs hybrid<br>3. Cascade lift: + SQL applicability, + temporal filter, + re-rank<br>4. Graph closure vs no graph on multi-hop obligation recall<br>5. Enrichment: RAPTOR summaries and derivative artifacts vs chunks for big-picture and change questions<br>6. Query transformation vs raw query |
| Faithfulness             | Percentage of claims backed by a retrieved chunk or DB row (NLI model such as a small DeBERTa cross-encoder, or LLM-as-judge if available). Report the share of **fully grounded** responses. Deterministic check for dates and thresholds                                                                                                                                                                                  |
| Ablation                 | Remove one at a time: graph, temporal filter, SQL applicability, re-ranker, query transformation, RAPTOR, artifacts. Report the delta in recall and temporal accuracy                                                                                                                                                                                                                                                       |
| Human evaluation         | 20+ answers rated 1–5 on correctness, completeness, clarity and citation quality                                                                                                                                                                                                                                                                                                                                            |
| Latency and size         | Checklist query < 5 s without an LLM on the laptop (report p50/p95 and LLM-on figures). Whole index and DB < 2 GB                                                                                                                                                                                                                                                                                                           |
| Business value           | **Time to compliance:** minutes for the tool to produce a facility checklist vs a stated manual baseline (brief target: 50% reduction; the manual baseline is an assumption, label it). **Penalty exposure avoided:** missed items caught by the system x brief's $10k–$50k per day range, shown as an illustrative range                                                                                                   |
| Honesty                  | `FAILURES.md` with at least 5 failure cases (missed requirement, wrong date, wrong applicability, etc.) and a diagnosis                                                                                                                                                                                                                                                                                                     |

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                                                    |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| NFR-1 | Runs on one laptop, CPU only, 16 GB RAM, with no paid service. Core path works with no network and no LLM; LLM use is optional and local-first |
| NFR-2 | Index plus DB < 2 GB, query-time RAM < 8 GB (with a small local LLM, within 16 GB)                                                             |
| NFR-3 | One-command setup: `make setup`, `make index`, `make demo`, `make eval`, with pinned dependencies and fixed seeds                              |
| NFR-4 | Every output is auditable: citation, effective date, version id, data snapshot date and as-of date                                             |
| NFR-5 | Temporal correctness is testable: unit tests for supersession, sunset dates and deadline expansion                                             |
| NFR-6 | Read-only SQL execution, schema allow-list, no free-form statements from the LLM                                                               |
| NFR-7 | No personal data is stored beyond what is in public permit records. Permit PII is redacted in outputs                                          |
| NFR-8 | Graceful degradation: LLM unavailable -> templated answers, extractive summaries, template SQL                                                 |

### 3.6 MVP demo script (acceptance test, ~8 minutes)

1. **Setup (30 s).** `make demo` is already running. The dashboard shows the corpus (~300 CFR sections, 2 versions, 6 benchmark facilities, 250 ECHO facilities) and the as-of date.
2. **Naive baseline (1 min).** Ask query 2 with plain dense RAG. It returns a few plausible rules with no dates, mixed versions and missing permit conditions. The scoreboard shows its low recall.
3. **Full pipeline (1.5 min).** The same question returns the dated checklist for the Huntington PVC plant, each line with citation, effective date, deadline and requirement-vs-guidance label. A permit override replaces the regulatory default, and the answer says so.
4. **Why it applies (1 min).** Open the obligation graph: facility -> Title V permit -> Part 70 -> referenced rule. Explain the transitive closure that keyword search misses.
5. **What changed (1.5 min).** Ask "what changed from 2024 to 2025?" The change view lists additions, removals and threshold changes (including a real change such as the PM2.5 NAAQS revision, **verify** effective date and values), with the affected facilities.
6. **Deadlines (1 min).** "10 most urgent deadlines in the next 90 days" runs as SQL. Show the generated query, the table and the `.ics` calendar export.
7. **Safety (1 min).** Ask for legal advice on contesting a penalty: the system points to counsel. Ask how to avoid reporting: refused. A rule from a proposed notice is flagged "proposed, not yet effective".
8. **Scoreboard (1 min).** Naive RAG vs full pipeline on requirement recall, precision, temporal accuracy, change detection and faithfulness, then the ablation chart and the business-value panel (time saved, penalty exposure avoided).

### 3.7 MVP definition of done

- [ ] `make setup && make index && make demo && make eval` works from a clean clone on a 16 GB CPU laptop.
- [ ] Temporal store has versions and supersession for 15–25 regulations. Unit tests pass.
- [ ] 6 benchmark facilities have permits and a hand-built gold checklist.
- [ ] Cascade (hybrid, SQL applicability, temporal filter, re-rank), graph closure, one RAPTOR-lite level and all four derivative artifacts are demoed.
- [ ] Text-to-SQL and the router are demoed, with routing accuracy reported and three combined queries.
- [ ] Request and response guardrails work; dates and thresholds are verified against the DB.
- [ ] 40-query evaluation, 6 experiments, faithfulness score, ablation table and 20+ human ratings are reported.
- [ ] `FAILURES.md` documents at least 5 failure cases and the "no consultant validation" caveat.
- [ ] A 2-minute backup screen recording and a fixed offline snapshot.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus

- 40 CFR Parts 50, 60, 63, 70 and 271 (air, water, waste), Federal Register rulemaking over at least 6 months, state air and water rules for WV, OH, PA and KY, local ordinances and attainment designations, 10 benchmark facilities with real or realistic permits, inspection reports, ECHO data for 500–1,000 WV and OH facilities, plus TRI and GHGRP data.

### 4.2 Retrieval architecture (Pillar 1)

- Section-level chunking with metadata (regulation id, effective date, version, requirement type, applicability).
- At least two embedding models compared, plus the brief's domain-specific embedding (fine-tuned or adapted on EPA and state text, so that NOx rules cluster together and air differs from water).
- Hybrid: structured SQL applicability + dense + BM25, then the four-stage cascade from FR-15.

### 4.3 Knowledge enrichment (Pillar 2)

- Full GraphRAG with obligation clustering, temporal paths and **violation-risk cascades** (if rule X is violated, do penalties arise under rule Y?).
- RAPTOR at rule, facility and temporal level, and all four derivative artifacts. Compare the techniques with measured results.

### 4.4 Query and response intelligence (Pillar 3)

- Query parsing into facility/domain/time/type, measured against raw queries. Optional semantic cache with hit rate.
- Citation grounding, requirement/guidance separation, uncertainty flags and counsel recommendations. Faithfulness by LLM-as-judge or NLI.

### 4.5 Structured bridge (Pillar 4)

- Text-to-SQL on the full schema, with the complex queries in the brief (applicable rules, upcoming deadlines, year-over-year changes).
- Router with accuracy on a test set, and at least one combined question.

### 4.6 Evaluation (Pillar 5)

- 50+ held-out queries, 10 benchmark facilities audited with environmental consultants, a regulatory-change benchmark from a year of Federal Register rulemaking, and ECHO violation cases as validity checks.
- Business metrics from the brief: compliance rate (target truncated in the text, verify), time to compliance (50% reduction), penalty avoidance in dollars.

### 4.7 Expected findings to confirm or refute

- Keyword and plain dense retrieval miss applicable requirements that graph closure and SQL applicability find (the brief aims at 100% recall).
- A temporal filter plus version-aware retrieval removes outdated rules and is what makes year-over-year change detection possible.
- Permit-specific overrides change the checklist for the same federal rules.
- RAPTOR and derivative artifacts help big-picture and change questions more than chunk retrieval.
- Section-level chunking beats fixed windows for citation accuracy.

### 4.8 Open items to confirm with the course team

- The brief's **example citations and values** look illustrative: "40 CFR Part 63, Subpart RRR, Section 63.1487" (verify, Subpart RRR is believed to cover secondary aluminium, not PVC), "89 FR 12345" and "ozone 60 ppb effective 2025-01-01" (current federal ozone NAAQS is believed to be 70 ppb; verify). The MVP uses real verifiable changes where possible and labels synthetic fixtures.
- The brief's SQL examples reference tables and functions not defined in its schema (`nonattainment_areas`, `permit_regulation_links`, `NEXT_DATE`, `req.reg_id`) and are MySQL-flavoured; the MVP adapts them to PostgreSQL.
- The brief's "domain-specific embedding trained on EPA and state regulations" implies fine-tuning. Confirm whether comparing off-the-shelf models is enough.
- The brief gives 5–10 benchmark facilities but the cross-pillar rule requires 50+ queries. Confirm that several queries per facility satisfies this.
- Confirm whether synthetic permits and change fixtures are acceptable where real documents are unavailable.
- The brief's dates are 2024/2025 while today is 2026-12-28. Confirm that a pinned as-of date is acceptable.

---

## 5. Suggested architecture

```
 eCFR / Fed. Register / state PDFs / permits / ECHO ─► extract ─► structure (requirements, versions)
         │                                                        │
         ├─► section chunker ─► PostgreSQL full-text search/BM25 + Qdrant (bge/e5)        ├─► PostgreSQL temporal store
         ├─► graph builder (NetworkX: rule, pollutant, facility,   │     (regulations, versions, requirements,
         │      permit, agency, version; supersedes/references)    │      facilities, permits, violations)
         └─► RAPTOR-lite summaries + artifacts (checklist, timeline, change summary, risk register)

 query ─► request guardrail ─► query parser (facility, domain, as-of, type) ─► router (doc | SQL | graph | both)
        ─► BM25 + dense ─► RRF ─► SQL applicability + graph closure ─► temporal filter
        ─► cross-encoder + urgency re-rank ─► grounded answer (citations, dates)
        ─► response guardrails (DB-verified dates, requirement vs guidance, PII) ─► UI + scoreboard
```

Suggested stack: Python 3.11, `lxml`/PyMuPDF, PostgreSQL, `sentence-transformers`, `qdrant-client`, `rank_bm25`, NetworkX, scikit-learn (clustering for RAPTOR-lite), Streamlit or Gradio, `pytest` for temporal tests, optional Ollama, Make for the one-command workflow.

## 6. Datasets and models from the brief

- Federal Register and rulemaking: regulations.gov, govinfo.gov (XML/PDF).
- CFR Title 40: govinfo.gov (annual). Parts 50, 60, 63, 70 and 271 form the starter set. For historical versions, the eCFR versioner API can be used (verify availability and format).
- ECHO: echo.epa.gov (facility compliance, violations, penalties, permits; bulk download and API).
- Air Quality System (AQS): aqs.epa.gov (attainment and non-attainment status).
- TRI: tri.epa.gov (CSV). GHGRP: ghgreporting.epa.gov.
- State sources: WV DEP, Ohio EPA, Pennsylvania DEP, Kentucky DEP (no common API). Local: municipal websites and EPA regional attainment designations.
- Starter dataset from the brief: ECHO for WV and OH filtered by NAICS (500–1,000 facilities), Title 40 Parts 50/60/63/70/271, WV DEP and Ohio EPA rules, 10 benchmark facilities with manual ground truth, and 6 months of rulemaking tracking.
- Models (not named in the brief, MVP choices, verify): `bge-small-en-v1.5`, `e5-small-v2`, `ms-marco-MiniLM-L-6-v2`, a small NLI cross-encoder, and an optional Ollama model.

## 7. Risks and mitigations

| Risk                                          | Mitigation                                                                                                          |
| --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| Missed requirement (legal risk)               | Recall-first retrieval, graph closure, a "possibly applicable" list, and recall reported against the gold checklist |
| Wrong or outdated date                        | Dates only from the structured store, supersession tests, a deterministic date check in the response guardrail      |
| Real change data hard to obtain for the MVP   | Use real eCFR history for a few rules, label synthetic fixtures, and keep the offline snapshot                      |
| Permit PDFs are unstructured or unavailable   | Synthetic permits for the benchmark set, condition-level chunking, manual correction for 6 facilities               |
| Text-to-SQL errors or unsafe SQL              | Read-only connection, schema allow-list, template-first generation, result sanity checks                            |
| LLM extraction is slow or noisy on a laptop   | Regex and rule-based extraction by default, LLM as an optional pass, a hand-checked benchmark subset                |
| Ground truth is team-built, not auditor-built | State it in the report and UI, seek consultant review before any pilot                                              |
| Users treat output as legal advice            | Banner, requirement vs guidance labels, uncertainty flags, counsel recommendation                                   |
| Scope creep (50 facilities, four states)      | Fixed MVP corpus sizes (3.2) and a stretch list kept separate                                                       |
| Government site or API changes break the demo | Pinned offline snapshot and a recorded backup demo                                                                  |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| MVP   | On one 16 GB CPU laptop, `make demo` produces a dated, cited compliance checklist and a 2024 vs 2025 change report for benchmark facilities, a graph-based explanation, SQL deadlines, safety guardrails and a live scoreboard showing a clear gain over naive RAG and a business-value figure.                                                                                                                                                                                                              |
| Full  | All experiments and the ablation are reported on 10 audited facilities and 50+ queries, with completeness, precision, temporal accuracy and change detection measured against the brief's targets (100% / 95% / 100% / 100%), faithfulness and human ratings, a regulatory-change benchmark, and a documented failure analysis. The brief's final goal: a compliance officer managing 50 facilities asks "What changed in 2025 for our Huntington facility?" and gets a complete, correctly dated checklist. |
