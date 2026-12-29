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
