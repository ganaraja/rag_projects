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
