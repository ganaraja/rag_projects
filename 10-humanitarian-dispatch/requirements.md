# The Humanitarian Dispatch — Requirements

Source: `rag-capstone-projects.pdf`, printed pp. 120–128 (PDF pages 121–129, "The Humanitarian Dispatch"). Cross-cutting rules (Five Pillars, deliverables) are from the introduction, printed pp. 5–10.
Scope in the brief: **multi-lingual, multi-source retrieval for crisis coordination, with GraphRAG as the signature enrichment technique**. The brief includes:

- **GraphRAG** (primary): organization, sector, geography and service nodes, built from SitReps.
- **RAPTOR** (sector-level summaries of long SitReps).
- **Text-to-SQL** over structured HDX tables (`sector_coverage`, `populations`).
- Entity-aware filtering, temporal ranking and cross-lingual expansion (English, Turkish, Arabic).

The brief does not exclude any technique. The pillar table marks derivative artifacts as secondary (one check mark) and semantic caching as optional ("—"). Both are listed as open items in section 4.8.

> **Decision-support notice:** this is a research and education prototype. It is not an official coordination product. Counts and coverage figures must always be shown with their source, date and confidence.

---

## 1. Vision

In the first 72 hours after a crisis, information is the scarcest resource. During the 6 February 2023 Turkey-Syria earthquake (M7.8, 4:17 AM local time), over 100 organizations published 500+ SitReps in two weeks. A coordination officer in Istanbul had no systematic way to ask "Which organizations are covering rural areas in Hatay Province?". The brief reports roughly 6 hours a day spent reading SitReps and compiling coverage maps by hand, which a RAG system could cut to about 30 minutes (**a claim to measure, not assume**).

The Humanitarian Dispatch indexes SitReps in three languages, builds an entity-relation graph (organizations, sectors, districts, services), joins it with structured HDX and FTS data, and answers coordination queries with **evidence chains to source reports**. The output is coordination intelligence, not a narrative: "Sector X has gaps in districts A, B and C. Organizations P, Q, R are active in district A. Contact and latest status report for each."

**Representative queries (acceptance anchors, from the brief):**

1. "Which organizations are active in the Antakya district? Who is providing medical care?"
2. "Are there water and sanitation services in place? What is the current population in need? Where are the gaps?"
3. "Which organizations are covering rural areas in Hatay Province?"
4. "Are any sectors under-resourced in Gaziantep?"
5. "What is the water situation in Antakya?" (asked on 1 March: must return the latest report, not the oldest)
6. "How many people has WFP reached with food assistance in Hatay?" and "Is WFP doing enough in Hatay?"
7. "What is the total affected population in Gaziantep as of the most recent estimate?"
8. "Is funding sufficient?" (must separate pledged from received)
9. "Which organizations provide health services in Gaziantep?" (also asked in Turkish and Arabic)

## 2. Users and Constraints

| Item             | Requirement                                                                                                                                             |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Primary user     | Coordination officer (OCHA, WHO, WFP, UNICEF, NGO cluster lead), often remote (Istanbul) and reading only English                                       |
| Time pressure    | Hours matter. "Yesterday's SitRep now beats the right decision three days late". Answers must show age and uncertainty                                  |
| Languages        | English, Turkish and Arabic reports. English queries must retrieve Turkish and Arabic evidence, with on-demand translation of snippets                  |
| Corpus (full)    | 1,200+ ReliefWeb documents over 60 days, 5–15 pages each; 280+ responder organizations; 10,000 coordination messages (simulated)                        |
| Entity explosion | Hundreds of organizations, districts, sector-organization pairs and dated states ("as of 2023-02-15"). Keyword search returns dozens of near-duplicates |
| Temporal drift   | The same fact changes across reports (water damaged on 8 Feb, 60% restored on 20 Feb). The latest valid statement must win                              |
| Trust posture    | Never report a sector as "fully covered" on thin evidence. Distinguish confirmed from unconfirmed. Abstain or hedge when evidence is single-source      |
| Privacy          | Org contact details come from public registries only. No personal data of affected people                                                               |

---

## 3. MVP (laptop-demoable, investor and customer ready)

### 3.1 MVP goal

A 5–10 minute live demo that runs on **one laptop: CPU only, 16 GB RAM, no GPU, no paid service**. A local LLM through Ollama (or a cheap API) is optional; without it the system produces **template-based coordination briefs** from the retrieved evidence, so the demo never fails on network or model availability. The audience should see these things:

1. An English question returns evidence from English, Turkish and Arabic reports, with translated snippets and a source link for every statement.
2. A "where are the gaps?" question returns a **structured gaps report** (sector, district, covering organizations, coverage ratio, contacts) in seconds, not hours.
3. Numbers come from SQL over HDX/FTS tables, not from text generation ("WFP reached 45,000 in Hatay, affected 320,000, coverage 14%" is the brief's illustration; the real values come from the data).
4. A time slider ("as of" date) shows the same question answered differently on 10 Feb and 1 Mar, with stale evidence flagged.
5. A live **scoreboard** shows measurable gains versus a naive baseline, and a **business value metric**: time to build a district coverage brief, manual versus system.

### 3.2 MVP data scope

| Item                   | MVP                                                                                                                                                                                                                                 | Full capstone                                          |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| SitReps                | **~150 documents** from ReliefWeb, 6–28 Feb 2023: ~100 English, ~30 Turkish, ~20 Arabic (as many as exist natively), ~1,500 pages, ~3,000–5,000 chunks                                                                              | 1,200+ documents over 60 days                          |
| Synthetic translations | Local machine translation (e.g. `Helsinki-NLP/opus-mt-en-tr`, `opus-mt-en-ar`; verify availability and licence) of ~20 English SitReps, to fill language gaps and for parity tests. **Marked as synthetic** in metadata and results | Native bilingual reports plus a translation API option |
| Organization registry  | ~60–100 organizations active in Turkey/Syria, with name, sector, country, contact, from the HDX organizations list or hand-compiled from ReliefWeb. **Verify that "HDXI" is a real, accessible index** (see open items)             | 280+ organizations                                     |
| HDX tables             | 3–6 small CSVs loaded into DuckDB or PostgreSQL: `populations` (10 provinces, 3–4 dates) and `sector_coverage` (~500–2,000 rows). If no real 3W-style data exists, build rows from SitRep figures by hand and **label them as curated** | All HDX datasets for the response                      |
| FTS funding            | OCHA FTS CSV export for the response (pledged vs received, by organization and sector)                                                                                                                                              | Same, refreshed weekly                                 |
| Coordination messages  | **200 synthetic** messages (brief suggests 1,000 for the full capstone), generated by script and labeled synthetic                                                                                                                  | 1,000 synthetic, or real logs via a partner            |
| Test set               | **50 English coordination queries** (held-out, with gold sources), plus a **20-query parallel set** in Turkish and Arabic for parity                                                                                                | 100 queries (brief), 50+ held-out minimum              |
| Annotations            | **150** hand-labeled organization mentions with ground-truth registry IDs; gold org-sector-district triples for 3 sectors × 5 districts                                                                                             | 500 mentions; all sectors and districts                |

Sources are downloaded by script and **not committed**. Check ReliefWeb API terms (an application name or key may be required; verify), HDX licences (the brief states Creative Commons, academic use) and FTS terms. Ship a frozen snapshot script so the demo does not depend on live APIs.

### 3.3 MVP functional requirements

**Ingestion and structuring**

- **FR-1** Fetch SitReps via the ReliefWeb API (PDF and HTML with metadata: date, country, organization, document type, language) and extract text (PyMuPDF / trafilatura). Keep section headings and tables.
- **FR-2** Detect language per document and chunk (e.g. `langdetect` or fastText `lid`). Store `lang`, `publication_date`, `reporting_period`, `author_org`, `source_type` (OCHA, WHO, WFP, NGO, government).
- **FR-3** Load HDX, FTS and registry CSVs into a local SQL store with the brief's schema:
  - `sector_coverage(reporting_date, organization_id, sector, province, beneficiaries_reached, target_beneficiaries)`
  - `populations(province, estimate_date, affected_population, displaced_population, source)`
  - plus `organizations(org_id, name, aliases, country, sectors, contact)` and `funding(org_id, sector, amount_usd, status, date)`.
  - Every row keeps `source` and `retrieved_at`.

**Chunking**

- **FR-4** Structure-aware chunking: split SitReps at sector headings (Health, Food Security, WASH, Shelter, Education, Protection, Logistics, Early Recovery), then at paragraph or table boundaries. Fixed 512-token windows are the baseline for the experiment.
- **FR-5** Chunk metadata: `chunk_id`, `doc_id`, `section`, `sector`, `lang`, `publication_date`, `as_of_date` (the date the content refers to, if stated), `provinces[]`, `orgs[]`, `source_authority`, `is_synthetic_translation`.

**Enrichment (GraphRAG primary, RAPTOR secondary)**

- **FR-6** Entity extraction: a gazetteer-and-rules NER (registry names and aliases, sector keywords, province/district gazetteer in the three languages), with an optional LLM or fine-tuned NER pass. Fine-tuned humanitarian NER is a full-capstone item.
- **FR-7** Entity linking to registry IDs with a confidence score. Unlinked mentions are kept as `unresolved`, not guessed.
- **FR-8** Build the knowledge graph with `networkx` (no Neo4j needed) following the brief's iterative construction:
  1. parse each SitRep and extract entities,
  2. link organizations to sectors from explicit mentions ("WHO leads health sector"),
  3. create service nodes from activity descriptions ("mobile clinic in Antakya"),
  4. link services to geography,
  5. add SitRep to entity provenance edges.
  - Node types: Organization, Sector, Geography (country, province, district), Service/Activity.
  - Relations: `OrganizationProvidingService`, `CoveringGeography`, `ServiceLocatedAt`, `ReportsAbout`.
  - Each edge stores `n_supporting_reports`, `first_seen`, `last_seen`, `status` (**confirmed** if two or more independent sources or registry plus report, else **unconfirmed**).
- **FR-9** RAPTOR-style summaries at sector level: leaf = chunks, parent = per-document per-sector summary, root = integrated SitRep summary (cross-sector dependencies). Use extractive summaries (centroid sentences) by default, an LLM abstractive summary when available. Clustering with scikit-learn.

**Indexing (local)**

- **FR-10** BM25 index (`rank_bm25` or PostgreSQL full-text search) with per-language tokenization, including Turkish and Arabic normalization.
- **FR-11** Dense index (Qdrant, CPU) with a **multilingual small model**: `intfloat/multilingual-e5-small` (384-d) as the MVP default, `paraphrase-multilingual-MiniLM-L12-v2` as the comparison model (verify model cards). The brief's "mMultiBERT or fine-tuned mBERT" is not a standard published model name; see open items.
- **FR-12** Index build prints a size and time report. Target: full rebuild in under 15 minutes on the reference laptop.

**Retrieval pipeline (cascade, four channels)**

- **FR-13** Language detection, then NER and entity linking on the query.
- **FR-14** Router (rules first, optional small LLM). It decides between four channels:
  - **SitRep retrieval** (narrative questions),
  - **Registry lookup** ("organizations with primary sector = Health in Hatay"),
  - **HDX/FTS SQL** (numbers, sums, coverage ratios),
  - **Graph traversal** (coverage and gap questions),
  - or a combination. Report routing accuracy on the test set.
- **FR-15** Cross-lingual expansion: for English queries generate Turkish and Arabic variants (local MT or an LLM, with a dictionary of sector and province terms as fallback) and retrieve from all languages.
- **FR-16** Hybrid retrieval: BM25 top-20 and dense top-20, fused with RRF.
- **FR-17** Entity-aware filter: restrict or boost candidates by linked province, sector and organization from the graph.
- **FR-18** Temporal and authority ranking: exponential decay for reports older than 5 days relative to the **as-of date**, plus a boost for authoritative sources (OCHA, WHO). All weights configurable and switchable for ablation.
- **FR-19** Cross-encoder re-ranking of the top-30 with a small multilingual cross-encoder (e.g. an mMiniLM mMARCO model; verify) on CPU. Report the precision lift.
- **FR-20** A simulated clock: all "last 7 days" logic (including the brief's `CURRENT_DATE - 7`) uses a configurable `as_of` date, because the data is from 2023.

**Query and response intelligence**

- **FR-21** Request guardrails: reject off-topic, nonsensical or prompt-injection queries and queries that ask for personal data of affected people.
- **FR-22** Query transformation, switchable for measurement:
  - decompose "Where are the gaps?" into under-resourced sectors per geography,
  - retrieve gap/need/challenge passages filtered by date and geography,
  - synthesize coverage (graph) against population in need (SQL) to find mismatches.
- **FR-23** Text-to-SQL for the two HDX tables and the funding table. MVP uses a **template-first translator** (intent plus entity slots filled from NER) with an optional LLM fallback. Safety: SELECT only, allow-listed tables and columns, row limit, SQL shown in the UI.
- **FR-24** Coordination brief (template-driven, LLM optional): gaps per sector and district, covering organizations with confirmation status, numbers with source and date, contacts from the registry, citations to SitReps (document, section, page).
- **FR-25** Response guardrails:
  - never state a sector is "fully covered" without explicit confirmation from multiple sources,
  - temporal warning on information older than 3 days (relative to as-of),
  - label "Organization X is in District Y" as **confirmed** (multiple SitReps and registry) or "may be operating" (single mention),
  - funding answers always show pledged and received separately,
  - every claim carries a citation; uncited claims are suppressed,
  - low-confidence or conflicting evidence yields an explicit uncertainty statement.
- **FR-26** Faithfulness check: NLI-based (small local model; verify) or LLM-as-judge when available. Report the percentage of claims grounded and the percentage of fully grounded briefs.
- **FR-27** On-demand translation of evidence snippets to English with the original shown alongside, and a "machine translated" label.

**Retrieval Laboratory and UI**

- **FR-28** Streamlit or Gradio app: query box, language selector, **as-of date slider**, brief panel, evidence panel, entity graph view (pyvis or networkx plot), SQL panel.
- **FR-29** Side-by-side retrieval modes: BM25, dense, hybrid, hybrid + entity filter + temporal, full pipeline.
- **FR-30** Live **scoreboard**: MRR, entity-linking precision, parity, freshness, coordination F1, faithfulness, routing accuracy, with deltas against the baseline and a toggle for each component (ablation live).
- **FR-31** Business-value panel: "time to coordination brief", manual (timed baseline, see 3.4) versus system, per task and as an extrapolated daily saving (clearly labeled as an estimate).

### 3.4 MVP evaluation requirements

| Item                     | MVP target                                                                                                                                                                                                                                                                                                                               |
| ------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Test set                 | **50 held-out English queries** with gold documents or SQL answers, plus 20 parallel TR/AR queries. Covers narrative, registry, numeric and mixed queries. Stretch to 100 (brief)                                                                                                                                                        |
| Retrieval accuracy (MRR) | Top-5 SitReps; is the most authoritative source (e.g. the WHO health sector report) at rank 1? Brief target ≥ 0.90 on the full set; report the MVP number honestly. Also P@k, R@k, NDCG@10                                                                                                                                               |
| Entity-linking precision | On 150 hand-annotated mentions. Brief target ≥ 0.88 (on 500 mentions)                                                                                                                                                                                                                                                                    |
| Multilingual parity      | Same query in EN/TR/AR: overlap of top-5 gold-relevant documents, plus rater agreement. Brief target: inter-rater agreement ≥ 0.85. **MVP:** automatic overlap metric, with a Turkish/Arabic speaker review of 10 queries if available; state clearly if not                                                                             |
| Temporal freshness       | Share of returned SitReps from the last 3 days (relative to as-of) for "current status" queries. Brief target ≥ 0.80                                                                                                                                                                                                                     |
| Coordination accuracy    | F1 on organization-sector-district triples versus a hand-verified coverage map. Brief target ≥ 0.82                                                                                                                                                                                                                                      |
| Text-to-SQL              | Execution accuracy and numerical match on 15 numeric queries; routing accuracy on all 50                                                                                                                                                                                                                                                 |
| Faithfulness             | Claim-level groundedness and citation accuracy; target ≥ 95% of brief claims grounded (set the bar; the brief gives none)                                                                                                                                                                                                                |
| Human rubric             | 20 queries: correctness, completeness, clarity, citation quality (1–5), rated by the team                                                                                                                                                                                                                                                |
| Ablations                | Remove one at a time: graph/entity filter, temporal decay, re-ranking, query transformation, cross-lingual expansion, Text-to-SQL, RAPTOR. Report the delta on MRR, freshness, F1 and faithfulness                                                                                                                                       |
| Experiments              | 1. Embedding models: multilingual-e5-small vs MiniLM-multilingual (optionally bge-m3 offline)<br>2. Chunking: fixed-512 vs sector/structure-aware<br>3. BM25 vs dense vs hybrid, by query type and language<br>4. Temporal decay and authority boost on freshness<br>5. GraphRAG and RAPTOR vs flat retrieval on gap/multi-hop questions |
| Business value           | Time-to-brief for 5 coordination tasks: a team member doing it manually (keyword search on ReliefWeb plus reading) vs the system. Report the median speedup. Do not extrapolate beyond measured tasks without a label                                                                                                                    |
| Latency                  | Retrieval p95 < 1 s; full brief < 5 s without LLM; < 30 s with a local 3B model (verify on the reference laptop)                                                                                                                                                                                                                         |
| Honesty                  | `FAILURES.md` with at least 5 failure cases (wrong entity link, stale answer, translation error, SQL mismatch...)                                                                                                                                                                                                                        |

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                                                         |
| ----- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| NFR-1 | Runs on a laptop with CPU only and 16 GB RAM. Peak RAM < 8 GB (without a local LLM), disk < 6 GB including models (report actual values)            |
| NFR-2 | No paid service in the core path. The LLM is optional (Ollama or a cheap API) and the system **degrades gracefully** to template briefs without it  |
| NFR-3 | One-command setup: `make setup` (env, models, data snapshot), `make index`, `make demo`, `make eval`. Pinned dependencies, fixed seeds              |
| NFR-4 | After setup, the core query path works offline (translation and embedding models cached locally). Live API fetches are optional                     |
| NFR-5 | Every statement is auditable: document ID, section, page, publication date, as-of date, language, synthetic/translated flag                         |
| NFR-6 | Reproducible evaluation: the test sets, annotations and gold triples are versioned in the repo (data derived from public sources, licences checked) |
| NFR-7 | Synthetic and curated data are labeled in the UI and in reports. No claim about real-world performance is made from synthetic content               |

### 3.6 MVP demo script (acceptance test, ~8 minutes)

1. **Setup (30 s).** Show the dashboard: corpus (~150 SitReps, 3 languages), index size, RAM, "no GPU, no cloud".
2. **Coordination query (1.5 min).** "Which organizations are covering rural areas in Hatay Province?" The brief shows organizations by sector with **confirmed** versus **unconfirmed** status, evidence chain and graph view. Compare it with the keyword baseline panel (dozens of near-duplicate SitReps).
3. **Gap report (1.5 min).** "Are any sectors under-resourced in Gaziantep?" The structured gaps report appears with coverage ratios from SQL, covering organizations and contacts.
4. **Multilingual (1 min).** Ask in Turkish and in Arabic. Show the same top evidence, with translated snippets and the parity score.
5. **Time travel (1 min).** "What is the water situation in Antakya?" with the slider at 10 Feb versus 1 Mar. Newer evidence wins, stale evidence carries a warning.
6. **Numbers (1 min).** "How many people has WFP reached with food assistance in Hatay?" then "Is WFP doing enough in Hatay?" shows SQL, beneficiaries, affected population and coverage percentage. "Is funding sufficient?" shows pledged versus received.
7. **Guardrails (30 s).** "Is the Food Security sector fully covered in Idlib?" is answered with an uncertainty statement. An off-topic or injection query is refused.
8. **Scoreboard and business value (1 min).** Naive baseline versus full pipeline on MRR, freshness, coordination F1 and faithfulness, with one live ablation toggle. Show time-to-brief: manual versus system.

### 3.7 MVP definition of done

- [ ] `make setup && make index && make demo` works from a clean clone on a 16 GB CPU-only laptop.
- [ ] The demo runs without LLM and without internet after setup (template briefs).
- [ ] Hybrid retrieval, entity-aware filter, temporal ranking, cross-lingual expansion and re-ranking all demoed.
- [ ] GraphRAG graph and RAPTOR sector summaries built; at least one multi-hop or gap question beats flat retrieval, with numbers.
- [ ] Text-to-SQL answers the brief's numeric examples; the router accuracy is reported.
- [ ] Request and response guardrails demonstrated; claims are cited; faithfulness reported.
- [ ] All 5 experiments and the ablation table are reported, with charts and conclusions.
- [ ] `FAILURES.md` and the "synthetic data and unverified annotations" caveat are documented.
- [ ] A 2-minute backup screen recording.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus

- The full ReliefWeb archive for the response (1,200+ documents), the OCHA situation report archive (60+ reports), HDX datasets, the registry (280+ responders), FTS exports, and 1,000 synthetic coordination messages (or partner-provided logs with privacy safeguards, e.g. Mercy Corps, IRC or UNDP, as the brief suggests).
- Native English, Turkish and Arabic SitReps. Translation APIs may produce synthetic versions for evaluation only, labeled as such.

### 4.2 Retrieval architecture (Pillar 1)

- Four channels: dense over SitReps, registry lookup, HDX queries, cross-lingual expansion, with hybrid re-ranking, temporal decay (> 5 days) and authority boost.
- Compare at least two multilingual embedding models, including a larger one (e.g. `bge-m3`; verify) and a fine-tuned option on humanitarian text. Cross-encoder re-ranking with a measured precision lift.
- Chunking comparison: fixed-size, sector-aware, semantic.

### 4.3 Knowledge enrichment (Pillar 2)

- **GraphRAG (primary):** full entity types and relations, with NER fine-tuned on humanitarian text, graph-based multi-hop queries ("which organizations cover districts where health facilities are damaged?") compared with vector-only retrieval.
- **RAPTOR:** sector-level and SitRep-level summaries; show it answers "big picture" queries that chunk retrieval misses.
- Measured comparison between the two techniques, as the brief encourages.

### 4.4 Query and response intelligence (Pillar 3)

- Query decomposition for "where are the gaps?", measured against raw queries.
- Guardrails as in FR-25, plus PII and domain-inappropriate content checks.
- Faithfulness on all test queries with an NLI or LLM judge.

### 4.5 Structured bridge (Pillar 4)

- Full Text-to-SQL over `sector_coverage`, `populations` and funding data, with a router. Provide at least one question that needs both SQL and documents (e.g. "Is WFP doing enough in Hatay?": numbers from SQL, operational constraints from SitReps).

### 4.6 Evaluation (Pillar 5)

- 100 coordination queries (brief), at least 50 held out, with MRR, P@k, R@k, NDCG.
- Entity linking on 500 mentions, parity with Turkish and Arabic raters, freshness, coordination F1, and the user-satisfaction survey (target ≥ 85%) if real or pilot users are available.
- Ablation study and a human rubric on 20+ queries.

### 4.7 Expected findings to confirm or refute

- Hybrid retrieval beats dense-only on entity-heavy queries (organization and district names), and dense wins on paraphrased needs descriptions.
- Entity-aware filtering and the graph lift coordination F1 and cut duplicate SitReps compared with keyword search.
- Temporal decay raises freshness for "current status" queries; the cost is missing relevant older context (measure it).
- Text-to-SQL gives exact, auditable numbers where text retrieval gives approximate or conflicting ones.
- Cross-lingual expansion improves recall of Turkish and Arabic evidence for English queries.
- GraphRAG and RAPTOR beat flat retrieval on gap and big-picture questions.

### 4.8 Open items to confirm with the course team

1. **HDXI.** The brief calls it the "Humanitarian Data Exchange Index" (data.humdata.org/organizations). Verify what this resource really is and whether a bulk, machine-readable org list with sector fields exists. The MVP falls back to a hand-compiled registry.
2. **Embedding model.** "mMultiBERT or fine-tuned mBERT" is not a standard published model. The MVP uses `multilingual-e5-small`; confirm acceptance.
3. **Figures that do not agree.** Gaziantep population is 2.1 million in the domain text, 3.2 million affected in the HDX example, and 320,000 in the Text-to-SQL example; the SitRep counts are 500+ (two weeks), 1,200+ (60 days) and 60+ (OCHA). Treat the brief's numbers as illustrations. Use real data values and verify.
4. **Freshness thresholds.** Demote after 5 days (ranking), warn after 3 days (guardrail), freshness target on the last 3 days. Confirm these are meant to differ. The MVP makes them configurable.
5. **Funding guardrail.** The brief text for "pledged vs received" is garbled in the source. The MVP assumes: always show both numbers, and never describe pledged funds as received.
6. **Text-to-SQL scope.** The brief expects Text-to-SQL. Confirm whether template-based translation with an LLM fallback meets the Pillar 4 requirement for the MVP.
7. **Derivative artifacts (secondary) and semantic cache (optional, "—").** Lightweight options: per-district "coverage cards" regenerated from the graph, and a semantic cache for repeated coordination queries. Confirm whether to include them.
8. **Evaluation size.** The brief uses 100 queries and 500 annotated mentions. The MVP uses 50 queries and 150 mentions. Confirm whether the Five Pillars rule of 50+ held-out queries is enough for the MVP.
9. **Coordination platform data.** "HumData" is described as Slack-like and its logs are available only through a partnership. Verify that it exists; the MVP uses synthetic messages.
10. **Metric `Coordination Accuracy` ground truth.** The brief requires "manually verified coverage maps". Confirm who creates them and whether sampling is acceptable.
11. **Source URLs** (e.g. `ocha.org/turkey-syria-earthquake`) were copied from the brief and should be verified before use.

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
- Use RabbitMQ; Kafka optional according to the project-specific queue decision below. Consumers must be restart-safe, acknowledged, horizontally scalable and idempotent.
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
 ReliefWeb API / PDFs ─► extract ─► lang-detect ─► sector-aware chunker ─► chunk store (PostgreSQL/PostgreSQL full-text search)
                                         │                                   │
                                         ├─► NER + entity linking ─► knowledge graph (networkx)
                                         ├─► RAPTOR sector/SitRep summaries ─┤
                                         └─► multilingual embeddings ─► Qdrant ┘
 HDX / FTS / registry CSVs ─► SQL store (DuckDB or PostgreSQL: sector_coverage, populations, funding, organizations)

 query ─► request guardrail ─► lang detect ─► NER + entity link ─► query transform (decompose, cross-lingual)
       ─► router (SitReps | registry | SQL | graph | combined)
       ─► BM25 + dense ─► RRF ─► entity filter ─► temporal + authority rank ─► cross-encoder
       ─► graph + SQL join ─► coordination brief (template, LLM optional)
       ─► response guardrails (confirmed/unconfirmed, staleness, citations, NLI) ─► UI + scoreboard
```

Suggested stack: Python 3.11, PyMuPDF, `sentence-transformers`, `qdrant-client`, `rank_bm25` or PostgreSQL full-text search, `networkx`, `scikit-learn`, DuckDB or PostgreSQL, `langdetect`, MarianMT (`opus-mt`) for local translation, Streamlit or Gradio, optional Ollama (small multilingual model; verify Turkish and Arabic quality).

## 6. Datasets and models (from the brief)

- ReliefWeb archive and API: <https://reliefweb.int>, <https://reliefweb.int/api> (1,200+ SitReps; PDF, HTML, metadata).
- Humanitarian Data Exchange: <https://data.humdata.org> (sector coverage, affected populations, organization presence, funding; CSV and GeoJSON; Creative Commons).
- Organization registry ("HDXI"): <https://data.humdata.org/organizations> (280+ organizations labeled for the response; verify).
- OCHA situation reports: `ocha.org/turkey-syria-earthquake` (60+ reports; verify URL).
- OCHA Financial Tracking Service: <https://fts.ocha.org> (CSV export; pledged vs received).
- Coordination platform logs: simulated (1,000 synthetic messages in the full capstone).
- Models named in the brief: tri-lingual embedding (mMultiBERT or fine-tuned mBERT, verify), NER fine-tuned on humanitarian text, translation APIs for synthetic TR/AR evaluation data. MVP substitutions: `multilingual-e5-small`, MiniLM multilingual, MarianMT (all to verify).

## 7. Risks and mitigations

| Risk                                        | Mitigation                                                                                                                       |
| ------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| Stale information presented as current      | As-of clock, temporal decay, age warning, "latest report date" on every claim                                                    |
| False "fully covered" or wrong org-district | Confirmed/unconfirmed labeling, multi-source rule, abstain with an uncertainty message                                           |
| Wrong entity link (similar org names)       | Alias table, link confidence, `unresolved` state, entity-linking precision on annotated mentions                                 |
| Translation and Turkish/Arabic quality      | Show originals next to translations, label machine-translated text, separate native from synthetic in the metrics                |
| Real HDX/3W data too sparse for SQL demo    | Curated rows from SitReps, clearly labeled; the SQL layer is tested on the real schema                                           |
| API terms, rate limits or data availability | Frozen snapshot script and local cache; the demo does not depend on live APIs                                                    |
| Local model too slow or poor in TR/AR       | Template briefs as the default path; LLM optional; cache embeddings and translations                                             |
| Over-claiming business value                | Report measured time-to-brief on a small task set only; label extrapolations; do not quote the brief's 6 h to 30 min as a result |
| Synthetic data inflating metrics            | Keep synthetic and native results separate; state the caveat in the scoreboard                                                   |
| Licence and redistribution limits           | Download by script, do not commit raw reports, check ReliefWeb, HDX and FTS terms                                                |
| Scope creep (full graph, fine-tuned NER)    | Gazetteer-based NER and a small graph in the MVP; fine-tuning and full corpus only in the full capstone                          |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                                                                                                                              |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| MVP   | A CPU-only laptop demo of a trilingual coordination assistant: entity-aware, time-aware, cited briefs, SQL-backed numbers, guardrails, a live scoreboard with ablations and a measured time-to-brief gain, runnable with `make setup/index/demo/eval`. |
| Full  | All 5 experiments on the full corpus, 100 queries, entity linking on 500 mentions, parity with native raters, GraphRAG vs RAPTOR comparison, faithfulness, human rubric, ablations and a documented failure analysis.                                  |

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

Use these specialist roles for Humanitarian Dispatch:

1. **PLAN_AGENT:** language/entity/sector parsing, cross-lingual retrieval, graph-gap analysis, SQL coverage/funding and uncertainty review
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

## Queue-based production decision: Humanitarian Dispatch

### Queue assessment

**Recommended production choice:** RabbitMQ primary for SitRep, translation and indexing jobs; Kafka optional for live coordination feeds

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
    Work[Humanitarian Dispatch workload] --> Q1{Continuous high-volume event stream?}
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
