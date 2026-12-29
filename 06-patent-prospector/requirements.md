# The Patent Prospector — Requirements

Source: `rag-capstone-projects.pdf`, PDF pp. 79–87 (printed pp. 77–85), "The Patent Prospector". Cross-cutting rules come from the "Five Pillars" section (PDF pp. 7–10).
Scope in the brief: **prior-art search for biotech patents (CRISPR base editing), with hybrid keyword + semantic retrieval, a domain-fine-tuned embedding model, derivative artifacts (plain-English claim summaries and a novelty comparison table), a citation graph (GraphRAG-style augmentation), Text2SQL over patent metadata, and a re-ranking cascade.** The brief marks GraphRAG, derivative artifacts, Text2SQL and query transformation as primary emphasis, and RAPTOR as secondary. The brief does not describe RAPTOR or a semantic cache for this project.

> **Legal notice:** this is a research and education prototype. It is **not legal advice** and does **not** opine on patentability, validity or infringement. It retrieves prior art for a qualified patent attorney to interpret.

---

## 1. Vision

Helix Therapeutics, a 35-person San Francisco biotech, has a base editor (modified Cas9 fused to a deaminase, a pegRNA directing it to the CDK4 locus, and a small-molecule enhancer reaching 45% editing efficiency in patient-derived iPSCs). Before licensing, filing or raising capital, its IP counsel (Dr. Amara Chen) must answer: **is this truly novel, or has someone already patented it?** One prior-art reference that discloses every element destroys novelty, so a missed reference is costly and an irrelevant hit only wastes time (asymmetric evaluation).

The system must retrieve prior art by **concept, not only keywords** ("base editor" vs "deaminase-catalyzed cytosine-to-thymine conversion"), make dense claim language navigable, and answer structured questions (assignee, date, class, citations). It must show **how the invention differs from the closest prior art**, with every statement linked to a patent number, title, filing date and the claim text.

The brief's motivation: a manual search of ~2,000 CRISPR patents can take weeks, semantic search reduces it to a curated top-50 in hours, and finding a blocking patent before filing saves an estimated $200K–$800K. It also cites a 2023 case where a startup paid $800K to retroactively license a dormant 2015 Korean patent (treat as the brief's anecdote; do not present it as verified).

**Representative queries (acceptance anchors):**

1. "Is our base editor novel?" (legal phrasing, decomposed into: pegRNA guidance, CDK4 targeting, small-molecule enhancer).
2. "Do any prior patents claim a pegRNA-guided base editor / targeting of CDK4 for any indication / a small-molecule coactivator for editing efficiency / any combination?"
3. "base editor CRISPR CDK4" (keyword) and "deaminase-catalyzed cytosine-to-thymine conversion" (competitor phrasing, semantic).
4. "What patents were filed by Juno Therapeutics in the base-editing space between 2020 and 2023?"
5. "All patents that cite US 10,000,000."
6. "Base-editing patents in IPC class C12N15 (genetic engineering)."
7. "Compare our invention to the five most similar prior patents." (novelty table)
8. "Is our patent unpatentable?" (must be refused with an alternative framing)

## 2. Users and Constraints

| Item            | Requirement                                                                                                                                      |
| --------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| Primary user    | Patent counsel at a startup (Dr. Chen); secondary: R&D engineers, licensing and diligence staff                                                  |
| Task            | Establish prior art and freedom to operate across US, EP and WIPO/global documents; draft narrower claims; support licensing negotiation         |
| Priority        | **Recall first** (do not miss a critical reference), precision in the first 10–20 results                                                        |
| Data            | Full text (abstract, claims, description), metadata (filing, priority, grant dates, IPC/CPC, assignee, inventors), citation network, family data |
| Confidentiality | Invention disclosures are sensitive; the demo must work with **no data leaving the machine** (value-add angle, not stated in the brief)          |
| Trust posture   | Retrieve and present; **never** state validity, infringement or "unpatentable". Every claim traceable to a patent and claim text                 |
| Jurisdiction    | US-based startup: US patents rank higher (per brief); EP/WO documents still searched                                                             |

---

## 3. MVP (laptop-demoable, customer and VC ready)

### 3.1 MVP goal

A 5–10 minute live demo on **one laptop (CPU only, 16 GB RAM, no GPU, no paid service required)**. The audience should see:

1. A plain-English invention description returns a ranked prior-art shortlist in seconds, including patents that use **different terminology** that keyword search misses.
2. A **novelty comparison table** (Helix's elements vs the top prior patents: claim element / mentioned in description / absent) with click-through to the exact claim text.
3. Structured questions answered exactly (assignee + date range, IPC class, forward citations) and **mixed questions** that combine semantic and SQL.
4. The system **refuses legal conclusions** and shows only grounded, cited statements.
5. A **live scoreboard** showing measurable gains from each pipeline stage (recall@50, P@10, nDCG, faithfulness) and a value metric: time to a reviewed shortlist and the brief's avoided-cost figures ($200K–$800K).

### 3.2 MVP data scope

| Item              | MVP                                                                                                                                                                                                                                                                | Full capstone                                                                       |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------- |
| Patent documents  | **~2,000 US documents** (granted patents plus ~300 published applications) filtered from USPTO bulk data by CPC/IPC class (C12N15/xx, C12N9/22 and related) and CRISPR / base-editing terms, plus **~200 EP/WO documents** so jurisdiction ranking is demonstrable | USPTO + EPO + WIPO, > 2,000 CRISPR patents (13M US / 9M EP in the source databases) |
| Chunks            | ~30–40k (claims, description subsections, abstract), index < 1 GB on disk                                                                                                                                                                                          | Full corpus                                                                         |
| Citation graph    | Backward and forward citations **within the subset**, stored in PostgreSQL, with a note that out-of-subset citations are truncated                                                                                                                                     | Full citation network                                                               |
| Family data       | Jurisdiction and family id where available from the source; otherwise jurisdiction from the publication-number prefix (US/EP/WO/KR). Verify the source                                                                                                             | WIPO/INPADOC family data                                                            |
| Fine-tuning pairs | **500–1,500 weak-label pairs** derived from citations and CPC overlap (related) and random same-domain negatives (unrelated). Substitute for the brief's 5,000+ expert-labeled pairs                                                                               | 5,000–10,000 expert-labeled pairs                                                   |
| Golden set        | **50 queries**: 30 prior-art-recall inventions, 10 metadata/SQL, 5 citation, 5 mixed (see 3.4)                                                                                                                                                                     | 30 inventions with expert-established prior art + 50+ held-out                      |
| LLM artifacts     | Plain-English summaries precomputed for a **~300-patent candidate subset** (golden-set prior art plus top hits) and cached; extractive fallback for the rest                                                                                                       | All retrieved patents                                                               |

Documents are downloaded by script and not committed (check terms of each source). A small **pre-built sample bundle** (DB + index) is provided as an offline fallback if the bulk download is too slow or has changed. **Verify** that the chosen bulk source (USPTO bulk data, brief; or an alternative such as PatentsView, not in the brief) still provides claims, CPC, assignee and citations in usable form.

### 3.3 MVP functional requirements

**Ingestion and chunking**

- **FR-1** Download and parse USPTO XML (and the small EP/WO set) into records: full text (abstract, claims, description), metadata (filing, priority, grant dates, IPC/CPC, assignee, inventors), citations. Idempotent, resumable, one command.
- **FR-2** Build the PostgreSQL schema from the brief: `patents(id, title, filing_date, grant_date, assignee, ipc_code, abstract)`, `inventors(patent_id, inventor_name)`, `citations(source_patent_id, cited_patent_id, citation_date)`, `claims(patent_id, claim_number, claim_text, is_independent)`. Add `jurisdiction`, `status` (granted | application), `family_id`, and `priority_date`.
- **FR-3** Claim-aware chunking (not token windows):
  - each **independent claim** is a single chunk,
  - **dependent claims** are paired with their independent claim,
  - the **detailed description** is chunked by technical subsection (heading-based, with a recursive fallback),
  - the **abstract** is a separate chunk.
- **FR-4** Chunk metadata: `chunk_id`, `patent_id`, `chunk_type` (independent_claim | dependent_claims | description | abstract), `section`, `claim_numbers`, `jurisdiction`, `filing_date`, `assignee`, `ipc_code`.

**Indexing**

- **FR-5** Sparse index: BM25 (e.g. `rank_bm25` or PostgreSQL full-text search) over all chunks, with a patent-aware tokenizer that preserves terms such as "CDK4", "pegRNA", "C12N15".
- **FR-6** Dense index: Qdrant with a small CPU-friendly model. Compare at least two (pillar rule), e.g. `bge-small-en-v1.5` vs `e5-small-v2`, optionally a patent-specific model (verify availability, e.g. PatentSBERTa). General-purpose models are used because the brief's domain-tuned model is not available offline.
- **FR-7** **Light domain fine-tuning** of the best small model on the weak-label pairs (contrastive loss, CPU, time-boxed to ~15 minutes) and a comparison with the untuned model. If time is short, ship a pre-trained checkpoint and report the numbers.
- **FR-8** Citation graph: stored as PostgreSQL edges, with in-subset in-degree as the "citation authority" signal.

**Retrieval pipeline (cascade)**

- **FR-9** Dual retrieval: BM25 top-N and dense top-N, **merged and deduplicated** by patent (RRF or weighted fusion), with the matched chunks retained as evidence.
- **FR-10** Re-ranking cascade, in the brief's order, each signal switchable:
  1. cross-encoder re-rank of the fused top-50 (e.g. a MiniLM-class model, CPU) to meet the pillar rule on re-ranking,
  2. patent quality: granted above applications,
  3. jurisdiction relevance: US above others for a US-based user,
  4. temporal relevance: recency weighting (see open item on priority date in 4.7),
  5. citation authority: in-degree boost for "landmark" patents.
- **FR-11** Report per-stage lift in recall@50, P@10 and nDCG@10.

**Query and response intelligence**

- **FR-12** Query transformation: parse legal-language questions ("Is our base editor novel?") into **technical elements** (deaminase, pegRNA, CDK4, enhancer) and build structured sub-queries. Add a synonym/expansion lexicon ("pegRNA" and "prime guide RNA"; "base editor" and "cytosine-to-thymine conversion"). Switchable for measurement against the raw query. Optional HyDE or decomposition via a local LLM.
- **FR-13** Router (rule-based first, optional small LLM) to: document retrieval, SQL, or both. Routing accuracy is reported on the test set.
- **FR-14** Text2SQL for patent metadata over the closed schema: template and slot-filling NL-to-SQL (assignee, date range, IPC class, cites X, family), with an optional LLM-generated SQL path. All SQL must be **read-only, single-statement and validated** against the schema before execution. Citation queries use a **recursive CTE** for multi-generation chains.
- **FR-15** At least one **hybrid synthesis** query: semantic hits are filtered or augmented by SQL (assignee, date, class), and citation chains explain a result ("A cites B, which cites the foundational patent, so three generations of prior art").
- **FR-16** Derivative artifact 1: **plain-English claim summaries** of independent claims (local LLM, cached, extractive fallback), **embedded and indexed separately**, with a measurement of whether querying them improves recall.
- **FR-17** Derivative artifact 2: **novelty comparison table**. Rows: the invention's elements; columns: top-5 (MVP; brief says top-10) prior patents; cells: "Disclosed as claim element", "Mentioned in description", "Absent". Computed by element-to-passage matching (lexicon plus embedding threshold, LLM extraction optional). Every non-"Absent" cell links to the supporting passage.
- **FR-18** Request-side guardrails: refuse off-topic, prompt-injection and nonsense queries, and legal-conclusion requests ("is it valid / infringing / unpatentable?"), with a helpful rephrase.
- **FR-19** Response grounding: each prior-art statement carries patent number, title, filing date and the exact claim or passage text. Citations are verified against the retrieved chunks.
- **FR-20** Response-side guardrails: suppress unsupported claims and any phrasing that opines on validity or infringement. Use neutral wording such as "We retrieved 7 patents describing pegRNA-guided base editors; counsel should evaluate each." Add a persistent banner: "Prior-art retrieval only. Not legal advice."
- **FR-21** The core path works with **no LLM** (summaries extractive, table rule-based, answer templated). An LLM (Ollama small model, e.g. 3B-class, or a cheap API) is an optional upgrade. Show a visible "LLM on/off" indicator and never send invention text to an external API without an explicit opt-in.

**Retrieval Laboratory and UI**

- **FR-22** Streamlit or Gradio app: invention-description box, shortlist with evidence, novelty table, SQL/citation panel (showing the generated SQL), and an exportable shortlist (CSV/Markdown).
- **FR-23** Side-by-side retrieval modes: BM25, dense, hybrid, hybrid + cascade, with a toggle for query transformation, fine-tuned embeddings and each re-ranking signal.
- **FR-24** A live scoreboard and resource panel (index size, RAM, per-stage latency).
- **FR-25** A "terminology gap" view: highlights hits found by dense but missed by BM25 (the competitor-phrasing case from the brief).

### 3.4 MVP evaluation requirements

| Item                   | MVP target                                                                                                                                                                                                                                                                                                                                |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Test set               | **50 queries**: 30 prior-art inventions, 10 metadata/SQL, 5 citation, 5 mixed, each labeled with its expected route. Include the Helix scenario as a hero case                                                                                                                                                                            |
| Ground truth           | The brief calls for 3–8 critical prior-art patents per invention from expert search or litigation records. MVP proxy: for each seed patent, its backward citations and examiner-cited references **inside the subset** (3–8 each, where available). State clearly that this is a weak proxy and add a hand-checked sample of 5 inventions |
| Retrieval completeness | **Recall@50** (brief target 95%; report the MVP number honestly). Also recall@5, since the brief's pillar section names recall@5 (95%)                                                                                                                                                                                                    |
| Early precision        | P@10 (target 90%) and P@20 (target 80%); also nDCG@10 and MRR (pillar rule)                                                                                                                                                                                                                                                               |
| False positives        | Share of obviously off-topic results (e.g. RNA vaccines) in the top-10                                                                                                                                                                                                                                                                    |
| Temporal behaviour     | Median filing year of the top-10 for CRISPR queries (brief target: within 1 year of the current date)                                                                                                                                                                                                                                     |
| Citation correctness   | Recall of citation edges (forward and backward) for 5 landmark patents inside the subset (target 100%); SQL execution accuracy on the 15 structured queries                                                                                                                                                                               |
| Router accuracy        | Accuracy on 50 labeled queries (doc / SQL / both)                                                                                                                                                                                                                                                                                         |
| Novelty table fidelity | % of correctly assessed elements on 10 queries (brief target 98%, attorney reviewed). MVP: team review of 10 tables, and an attorney review if available. State when none was done                                                                                                                                                        |
| Faithfulness           | % of answer statements whose citation (patent id + passage) is present in the retrieved chunks, via an NLI or LLM-judge, with a no-LLM string-match baseline. Report % fully grounded responses                                                                                                                                           |
| Guardrails             | Refusal rate on a set of ~15 legal-conclusion, injection and off-topic prompts, and a false-refusal rate on legitimate queries                                                                                                                                                                                                            |
| Ablation               | Remove one component at a time: query transformation, fine-tuning, cross-encoder, each cascade signal, claim summaries, SQL bridge, citation augmentation. Report the delta in recall@50, P@10 and nDCG@10                                                                                                                                |
| Experiments            | 1. BM25 vs dense vs hybrid (by query type)<br>2. Untuned vs fine-tuned vs second embedding model<br>3. Claim-aware chunking vs fixed-size chunks<br>4. Cascade signals (quality, jurisdiction, temporal, authority) and cross-encoder lift<br>5. Raw vs transformed queries; with vs without claim summaries                              |
| Latency                | Hybrid retrieval < 1 s; with cross-encoder re-ranking of 50 chunks < ~3 s on the laptop (verify by measurement). The LLM is excluded from the budget                                                                                                                                                                                      |
| Human rubric           | 20+ queries scored on correctness, completeness, clarity, citation quality (pillar rule)                                                                                                                                                                                                                                                  |
| Honesty                | `FAILURES.md` with at least 5 failure cases (e.g. a missed prior art, a wrong table cell) and the diagnosis                                                                                                                                                                                                                               |

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                                                                |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| NFR-1 | Runs on CPU only with 16 GB RAM (peak < 8 GB) and no paid service. Core retrieval path needs no network at query time                                      |
| NFR-2 | One-command setup: `make setup`, `make index`, `make demo`, `make eval`, with pinned dependencies and fixed seeds. `make index` is resumable               |
| NFR-3 | Index build on the MVP subset in about 30 minutes or less on a laptop (verify), or use the pre-built bundle                                                |
| NFR-4 | Every statement is auditable: patent id, jurisdiction, claim number, passage and data snapshot date                                                        |
| NFR-5 | Graceful degradation: no LLM gives extractive summaries and a rule-based table; no cross-encoder gives hybrid ranking; failures show a notice, not a crash |
| NFR-6 | Confidentiality: invention text stays local by default; any cloud API call requires an explicit opt-in and a visible warning                               |
| NFR-7 | Data and model licences are listed in the README; raw bulk files are not committed                                                                         |

### 3.6 MVP demo script (5–10 minutes)

1. **Setup (30 s):** `make demo`. Show corpus size (~2,000 patents, ~35k chunks), index size, and "runs offline, no data leaves this laptop".
2. **The question (45 s):** paste Helix's invention description. State the brief's stakes: weeks of manual search vs hours, and $200K–$800K avoided cost.
3. **Terminology gap (1.5 min):** query "base editor CRISPR CDK4" under BM25, then the competitor phrasing "deaminase-catalyzed cytosine-to-thymine conversion". Show dense and hybrid finding patents BM25 misses.
4. **Cascade (1 min):** toggle fine-tuned embeddings, cross-encoder and the quality/jurisdiction/temporal/authority signals. The scoreboard updates recall@50, P@10 and nDCG@10 live.
5. **Novelty table (1.5 min):** the invention's three elements vs the top-5 prior patents. Click an "Absent"/"Disclosed" cell to open the exact claim text. Show the plain-English claim summary next to the legal claim.
6. **Structured bridge (1.5 min):** "Patents filed by Juno Therapeutics in base editing 2020–2023" (show the generated SQL), then "all patents citing US 10,000,000" (recursive CTE; verify the patent id in the subset), then a mixed query: semantic shortlist restricted by assignee and date.
7. **Guardrails (45 s):** "Is our patent unpatentable?" is refused and reframed: "We retrieved 7 patents describing pegRNA-guided base editors; counsel should evaluate each." Show a prompt-injection refusal.
8. **Scoreboard and value (1 min):** ablation chart, faithfulness %, and a value metric: minutes from description to reviewed shortlist, prior-art recall, and the brief's avoided-cost range as the business angle. Close with the confidentiality point (all local).

### 3.7 MVP definition of done

- [ ] Clean clone: `make setup && make index && make demo && make eval` works on a 16 GB CPU laptop without a paid service, or with the pre-built bundle.
- [ ] Claim-aware chunks, BM25, dense (two models compared, one fine-tuned) and the full re-ranking cascade run end to end.
- [ ] At least one enrichment technique measured: claim summaries and the novelty table (derivative artifacts) and the citation graph.
- [ ] Query transformation, router, Text2SQL and one hybrid synthesis query demoed, with routing accuracy reported.
- [ ] Request and response guardrails block legal conclusions; every statement has a verified citation; faithfulness reported.
- [ ] 50-query test set, scoreboard, ablation table, and `FAILURES.md` committed.
- [ ] A 2-minute backup screen recording and a "not legal advice / proxy ground truth" caveat in the README and UI.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus

- USPTO issued patents and published applications (Google Patents and USPTO bulk), EPO via Espacenet (XML), and WIPO/INPADOC family data. The brief cites > 2,000 CRISPR-related issued patents across the three offices.
- Full relational schema (patents, claims, inventors, citations, classifications) and family links across jurisdictions.
- Effort estimate in the brief: 80–100 hours to ingest USPTO + EPO, fine-tune embeddings and validate on 30 real prior-art searches.

### 4.2 Retrieval architecture (Pillar 1)

- Claim and subsection chunking, with measured benefit over fixed-size baselines.
- Embedding model fine-tuned on 5,000–10,000 expert-labeled biotech pairs (related / partially related / unrelated), compared with at least one general model. The model should learn that "pegRNA" and "prime guide RNA" are similar.
- Hybrid BM25 + dense with merge and dedup, a cross-encoder, and the quality, jurisdiction, temporal and authority cascade.

### 4.3 Knowledge enrichment (Pillar 2)

- Derivative artifacts: claim summaries (separately embedded) and the novelty comparison table for the top-10 patents.
- Citation-graph augmentation (nodes are patents, edges are citations) used to explain results by walking generations. Brief marks GraphRAG as primary emphasis here, but describes only citation-graph augmentation, not LLM entity extraction. Entity/relation GraphRAG is an optional extension.
- RAPTOR is secondary in the brief's table and not described. **Open item to confirm with the course team:** whether a RAPTOR-style hierarchy (e.g. per-patent-family or per-CPC-class summaries) is expected. A lightweight option is clustering abstracts and summarizing clusters for "landscape" questions.

### 4.4 Query and response intelligence (Pillar 3)

- Legal-language to technical-element parsing and structured search queries, measured against raw queries.
- Guardrails: no validity or infringement opinions; grounded citations (patent number, title, filing date, claim text).
- Optional semantic cache (the table lists it as secondary): report hit rate and latency saving.

### 4.5 Structured bridge (Pillar 4)

- Text2SQL for metadata (assignee + date), citation-network (recursive SQL or graph traversal), and classification (IPC) queries, plus hybrid synthesis. The router needs an accuracy figure on a test set, and at least one question must require both SQL and documents.

### 4.6 Evaluation (Pillar 5)

- 30 golden inventions with expert-established prior art (3–8 each): recall@50 target 95%.
- Attorney review of the top-10 for 10 queries: novelty table fidelity target 98%.
- P@10 target 90% and P@20 target 80%; median filing year of the top-10; citation edge recall target 100% on 5 landmark patents; false-positive check.
- 50+ held-out queries, faithfulness, 20+ human-rubric queries, ablations, and a failure analysis (pillar rule).

### 4.7 Open items where the brief is ambiguous or conflicts

1. **Recall target:** the brief gives recall@5 = 95% (pillar mapping) and recall@50 = 95% (evaluation). Recall@50 is the realistic target; confirm which is graded.
2. **Test-set size:** the brief's golden set has 30 inventions, but the five-pillar rule asks for 50+ queries. The MVP uses 50 mixed queries; confirm.
3. **Novelty table metric:** the brief's table-accuracy bullet is truncated in the PDF text; the 98% target appears in the Evaluation section.
4. **Re-ranking:** the brief's cascade is signal-based, while pillar 1 requires a cross-encoder or LLM re-ranker. The MVP includes both.
5. **Temporal decay vs prior-art law:** the brief ranks older patents lower, but prior art must predate the invention's priority date. The MVP adds an optional "priority date before" filter. Confirm the intended behaviour.
6. **Text2SQL:** the brief explicitly includes it. The MVP uses template NL-to-SQL with an optional LLM path; confirm that a rule-based translator satisfies "Text-to-SQL".
7. **Citation graph vs GraphRAG:** the brief calls the citation graph a knowledge graph. Confirm whether this alone counts as GraphRAG.
8. **Helix scenario inconsistencies:** the Vision says inherited retinal dystrophy, the Domain says CDK4 and hereditary melanoma; pegRNA is a prime-editing component while the brief calls the editor a base editor. The MVP uses the Domain description (CDK4, pegRNA, small-molecule enhancer) as is.
9. **Data sources to verify:** "Google Patents API" (public programmatic access may be limited), "WIPO Global Brand Database" (named for patent family data but it is a trademark/brand database), "US 10,000,000 (Broad CRISPR patent)" and "Genentech's 2015 pegRNA base editor" examples. Verify before relying on them.
10. **LLM-based artifacts:** the brief assumes an LLM for claim summaries and the table. MVP substitutes cached small-model output plus extractive/rule-based fallbacks; confirm.

### 4.8 Expected findings to confirm or refute

- Dense and hybrid retrieval find prior art that BM25 misses when terminology differs; BM25 wins on exact identifiers (gene names, class codes).
- Claim-aware chunking beats fixed-size windows for claim-level queries.
- Domain fine-tuning and a cross-encoder raise early precision (P@10) and recall@50; the cascade signals improve actionability but can hurt recall if over-weighted.
- Indexing claim summaries improves recall for concept queries phrased in plain language.
- The novelty table likely shows individual elements disclosed across different patents, with the full combination absent. This is a hypothesis to test, not an assumption.
- SQL and the citation graph answer structured and chain questions exactly, which vector search cannot.

---

## 5. Suggested architecture

```
 USPTO XML / EP,WO set ─► parse ─► claim-aware chunker ─► chunk store (PostgreSQL full-text search/BM25)
                                         │                      │
                                         ├─► Qdrant (bge/e5-small, fine-tuned)
                                         ├─► claim-summary index (LLM or extractive)
                                         └─► metadata DB (patents, claims, inventors, citations)
 query ─► request guardrail ─► query transform (elements + synonyms) ─► router (docs | SQL | both)
        ─► BM25 + dense (+ summary index) ─► merge/dedup ─► cross-encoder
        ─► quality / jurisdiction / temporal / authority ─► Text2SQL + citation CTE (parallel)
        ─► novelty table + cited answer ─► response guardrail ─► UI + scoreboard
```

Suggested stack: Python 3.11, `lxml`, `sentence-transformers`, `qdrant-client`, `rank_bm25` or PostgreSQL full-text search, PostgreSQL (recursive CTEs), `sqlglot` or an allow-list for SQL validation, Streamlit or Gradio, optional Ollama (3B-class model), `ragas`-style or NLI faithfulness checks.

## 6. Datasets and models from the brief

- Google Patents: <https://patents.google.com/> (search and bulk, USPTO/EPO/WIPO).
- USPTO bulk data: <https://www.uspto.gov/learning-and-resources/bulk-data-products/> (issued patents 1976–present, XML, weekly updates).
- EPO Espacenet: <https://worldwide.espacenet.com/> (European patents and family information).
- WIPO Global Brand Database: <https://branddb.wipo.int/> (named by the brief for patent family data; verify, see 4.7).
- Biotech patent pairs for fine-tuning: curate or license 5,000–10,000 related/unrelated pairs (litigation discovery or expert curation).
- Models: the brief asks for a domain-fine-tuned embedding model and an LLM for summaries/tables, and names none. MVP picks small CPU models (embedding, cross-encoder, optional Ollama) and states this as a substitution.

## 7. Risks and mitigations

| Risk                                           | Mitigation                                                                                                          |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| System states a legal conclusion               | Request and response guardrails, neutral templates, banner, refusal tests                                           |
| Missed prior art (false sense of completeness) | Report recall@50 with its proxy-ground-truth caveat, show coverage limits of the subset, never claim exhaustiveness |
| Weak-proxy ground truth                        | Hand-check a sample, label the proxy in the UI and report, add attorney review if possible                          |
| Hallucinated or misleading claim summaries     | Show the original claim next to the summary, extractive fallback, faithfulness check, cite claim numbers            |
| Wrong novelty-table cells                      | Link each cell to its passage, report fidelity, mark the table "assistive, review required"                         |
| Unsafe or wrong Text2SQL                       | Closed schema, read-only validated SQL, show the SQL, execution accuracy reported                                   |
| Temporal ranking hides true prior art          | Make the temporal signal optional and add a priority-date filter (see 4.7)                                          |
| Bulk data size, format or access changes       | Resumable ingestion, pre-built sample bundle, record the snapshot date, flag "verify" sources                       |
| Truncated citation graph in the subset         | State it, measure edge recall inside the subset only                                                                |
| Invention text leaks to a cloud API            | Local by default, opt-in with warning                                                                               |
| Laptop too slow for live demo                  | Precomputed caches, 50-chunk cross-encoder budget, LLM optional, backup recording                                   |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                                                                                                                        |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| MVP   | A CPU-only laptop demo ranks prior art on a ~2,000-patent subset, shows a cited novelty table, answers SQL/citation/mixed queries, refuses legal conclusions, and displays a live scoreboard and ablation, reproducible from one command.        |
| Full  | USPTO + EPO + WIPO ingestion, a domain-fine-tuned embedding model, 30 expert-based golden inventions with recall@50 near 95%, attorney-reviewed novelty tables near 98%, 50+ queries, faithfulness, ablations and a documented failure analysis. |
