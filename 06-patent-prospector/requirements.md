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

Use these specialist roles for Patent Prospector:

1. **PLAN_AGENT:** invention-element decomposition, patent retrieval, claim comparison, novelty-table verification and legal-conclusion guardrail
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

## Queue-based production decision: Patent Prospector

### Queue assessment

**Recommended production choice:** RabbitMQ primary for bulk patent ingestion and embedding jobs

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
    Work[Patent Prospector workload] --> Q1{Continuous high-volume event stream?}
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
