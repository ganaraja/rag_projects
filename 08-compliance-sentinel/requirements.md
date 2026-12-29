# The Compliance Sentinel — Requirements

Source: `rag-capstone-projects.pdf`, PDF pp. 99–110 (printed pp. 97–108), "The Compliance Sentinel". Cross-cutting rules from the "Five Pillars" section (PDF pp. 7–10).
Scope in the brief: **regulatory monitoring and impact assessment for a US regional bank, treated as a RAG problem**. The brief **includes**:

- **RAPTOR** hierarchical summaries (section, chapter, act), versioned.
- **Derivative artifacts**: the Regulatory Change Bulletin and the Impact Checklist.
- A **regulatory metadata database** with SQL queries (the brief's "Structured Bridge (Text 2SQL)" pillar).
- **Semantic caching** (marked "highly valuable here").
- **Query transformation** from business question to regulatory question.

The brief does **not** describe GraphRAG in its design text. The affinity table marks it as secondary only, and the schema has a `cross_references` table. See open items in section 4. Nothing in the brief is explicitly excluded.

> **Safety notice:** this is a research and education prototype. It is **not legal advice** and not a substitute for a qualified compliance officer, counsel or the official text of the regulation. The brief's own guardrail is that the system must flag low-confidence answers for human expert review.

---

## 1. Vision

The Chief Compliance Officer of Cornerstone Bank (a $12 billion regional bank in Dallas) reads a regulatory change on Monday morning: for example a Federal Reserve clarification to the Volcker Rule, or an SEC proposal updating short-sale and beneficial-ownership disclosure. She must find which divisions, policies, systems, training and documents are affected. The manual process takes **40–80 hours per major change** (brief). The brief's example: a large US bank spent **$2.3M** remediating a missed Dodd-Frank requirement that went undetected for 18 months.

The Sentinel treats this as a RAG problem. It:

- ingests the regulatory corpus,
- retrieves the existing rules a change modifies and explains the difference,
- builds hierarchical summaries (change, section, chapter, act),
- generates derivative artifacts (change bulletin, impact checklist),
- caches frequent questions, and
- cites every statement to a regulation, section, effective date and version.

The brief's target is to cut the 40–80 hours to **4–8 hours** and make the process auditable.

**Representative queries (acceptance anchors, taken from the brief):**

1. "What capital requirements apply to mortgage-backed securities?" (frequent, cacheable)
2. "Are we covered by the Volcker Rule?"
3. "What customer information must we collect under FinCEN's Customer Due Diligence rule?"
4. "Can we lend to that client?" (business language, maps to KYC/CIP, BSA/AML, CRA)
5. "Should we disclose this position?" (maps to Regulation SHO, Schedule 13D, Regulation FD)
6. "What are my disclosure obligations?" (high level, act-level summary first)
7. "What counts as a 5% position if I have options on the underlying stock?" (detailed, subsection first)
8. "Find all regulations amended in the last 6 months." / "Find all rules applicable to broker-dealers in Texas." (SQL on metadata)
9. Change scenario: the SEC proposal on Regulation SHO / Schedule 13D (new "within 2 business days of reaching 5%" timing, versus "promptly"). Which divisions, systems, policies, training and documents are affected?

## 2. Users and Constraints

| Item             | Requirement                                                                                                                                                                                   |
| ---------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Primary user     | Chief Compliance Officer and compliance analysts; secondary users: risk team, CFO, external auditors                                                                                          |
| Bank profile     | Cornerstone Bank: retail, commercial, wealth management, capital markets (small, client-driven FX and fixed-income desk). Regulators: Fed (BHC), OCC, FDIC, SEC, FINRA; Basel III via the Fed |
| Load             | Dozens of regulatory changes per year; many repeated questions from different teams                                                                                                           |
| Stakes           | A missed rule or misread cross-reference leads to violations, fines or criminal liability. **Wrong or incomplete is worse than no answer**                                                    |
| Auditability     | Every answer must cite regulation ID, section title and full-text excerpt, effective date, and version or amendment note                                                                      |
| Time sensitivity | Newer and effective rules supersede older and proposed ones. Answers must state the effective date and any pending change                                                                     |
| Safety posture   | Confidence < 85% or ambiguous rule: flag for human expert review and cite both the rule and the Fed's interpretive guidance (brief)                                                           |

---

## 3. MVP (laptop-demoable, customer and investor ready)

### 3.1 MVP goal

A 5–10 minute live demo on **one laptop (CPU only, 16 GB RAM, no GPU)** with **no paid service required**. The audience should see these five things:

1. A business question ("Can we lend to that client?") is turned into the right regulatory question, and answered with citations, effective dates and a "human review" flag when confidence is low.
2. Rule-ID lookups (exact match) and conceptual questions both work, and a live scoreboard shows what the cascade adds over plain keyword or plain vector search.
3. High-level questions are answered from the RAPTOR summary tree, and detailed ones from the exact subsection.
4. A new Federal Register document is dropped in, and within minutes the system produces a **Change Bulletin** (old versus new language) and an **Impact Checklist**. This replaces the 40–80 hours of manual work. The demo shows the measured elapsed time.
5. Repeated questions return from the **semantic cache** instantly, with a staleness note. Unsafe or advisory requests ("how do we avoid disclosing") are refused and escalated.

**Business angle / value metric:** analyst hours per regulatory change (brief baseline 40–80 h, target 4–8 h). Show the demo's measured time-to-bulletin next to the baseline. Show the cache hit rate as latency and cost saved. Any annual savings figure on screen is **illustrative** and must be labelled so (e.g. changes per year times hours saved).

**Laptop constraints:** one local LLM is optional (Ollama, 3B class) or a cheap API. With no LLM, the system degrades gracefully to extractive summaries, templated bulletins and verbatim cited excerpts. Heavy steps (embedding, RAPTOR summaries, summary-level indexing) run once in `make index` and are cached.

### 3.2 MVP data scope

| Item               | MVP                                                                                                                                                                                                                                                                                                                             | Full capstone                                                                                   |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| Regulations        | ~**200–300 regulation sections** (~500–800 pages, ~3,000–5,000 chunks including summaries) across the brief's agencies: SEC (Schedule 13D / Rule 13d-1, Regulation SHO, Rule 10b-5, Regulation FD), Volcker Rule (Dodd-Frank Sec. 619), BSA/CDD and CIP, Basel III capital (US implementation), a FINRA suitability-type subset | > 50,000 pages: all sources in the brief                                                        |
| Change documents   | **5–8** Federal Register proposed/final rules (5–50 pages each) in a local `fixtures/` folder, including the brief's Regulation SHO / Schedule 13D scenario if the actual document can be located (**verify**; otherwise a clearly labelled synthetic amendment)                                                                | Live monitoring via Federal Register API or RSS                                                 |
| Metadata DB        | PostgreSQL `regulations`, `sections`, `amendments`, `cross_references` (brief schema), populated for the MVP corpus                                                                                                                                                                                                                 | Entire corpus                                                                                   |
| RAPTOR tree        | Section, chapter and act levels for **~25 rules** (~100–150 summary nodes). Extractive by default, LLM abstractive if Ollama is available                                                                                                                                                                                       | All rules, re-generated and version-stamped on amendment                                        |
| Golden set         | **50 questions** authored by the team from the brief's examples, with answers verified against the source text. **No bank partner or compliance expert is assumed** (state this)                                                                                                                                                | 50–100 real compliance questions verified by Cornerstone's compliance team and auditors (brief) |
| Semantic cache log | A **synthetic** log of ~200 query paraphrases for the hit-rate test (clearly labelled synthetic)                                                                                                                                                                                                                                | Real usage logs                                                                                 |

Downloads are scripted (`make setup`), never committed. Source terms are public per the brief, but **record the retrieval date and version of each source**.

### 3.3 MVP functional requirements

**Ingestion and chunking**

- **FR-1** Ingest regulation text from XML/HTML/PDF (e.g. `lxml`, PyMuPDF). Preserve numbering, headings, paragraphs and tables.
- **FR-2** Chunk by **regulatory hierarchy, not token count**. Levels: act, chapter/rule, section, subsection. The mapping onto CFR structure (title, part, subpart, section, paragraph) is documented (see open items).
- **FR-3** Chunk metadata (brief schema): regulation ID (e.g. `17 CFR 240.13d-1`), effective date, version history, applicability (bank types, activities, entities), cross-references, level, source URL and retrieval date, status (proposed | final | superseded).
- **FR-4** Populate the PostgreSQL metadata DB:
  - `regulations(id, title, agency, effective_date, superseded_by, version)`
  - `sections(regulation_id, section_number, section_title, applicability_type)`
  - `amendments(regulation_id, amendment_date, prior_language, new_language)`
  - `cross_references(from_regulation, to_regulation, reference_type)`
  - Record how each row was populated (parsed or hand-entered) and a QA sample.

**Indexing**

- **FR-5** BM25 index (PostgreSQL full-text search or `rank_bm25`) with boosted fields for regulation ID and title.
- **FR-6** Dense index in Qdrant with a small local embedding model: `bge-small-en-v1.5` (384-d) as default, compared with `e5-small-v2`. The brief fine-tunes on compliance query-regulation pairs. The MVP makes that an optional stretch (a few hundred synthetic pairs), not a requirement (open item).
- **FR-7** Summary nodes (RAPTOR levels) are embedded and indexed separately with a `level` field.
- **FR-8** An index build report: chunk counts per level, disk size, build time, RAM.

**Enrichment (Pillar 2)**

- **FR-9** RAPTOR bottom-up: section summaries (~5 sentences), chapter summaries (~1 paragraph), act summaries (~1 page). Each node has a version date and a link to its children. Rebuilding on amendment is demonstrated for one rule.
- **FR-10** Level-aware retrieval: a high-level question prefers act/chapter nodes and a detailed one prefers section/subsection nodes. A simple classifier or rule picks the level, and the choice is shown.
- **FR-11** Derivative artifact generation. Given a new document:
  - **Change Bulletin**: name and source, change summary, side-by-side old versus new language, effective date and transition period, affected bank types, action items.
  - **Impact Checklist**: regulation ID and title, affected divisions (retail, commercial, wealth, trading, risk, compliance), systems, policies, training, documentation tasks.
  - The MVP uses a local `cornerstone_profile.yaml` (divisions, systems, policies) so the checklist is concrete. It is clearly labelled a fictional profile.
- **FR-12** Change detection: poll `fixtures/` (and optionally the Federal Register API or RSS, **verify current API**) and link each new document to the existing rules it amends via retrieval plus cross-references.

**Retrieval pipeline (Pillar 1)**

- **FR-13** Cascade: BM25 top-30 and dense top-30, fused with RRF, then a small cross-encoder re-ranks the top-30 (e.g. `cross-encoder/ms-marco-MiniLM-L-6-v2`, **verify availability**). Report precision lift from each stage.
- **FR-14** Applicability and recency re-ranking (brief): newer beats older, effective beats proposed, and rules are scored against the bank profile (charter type, divisions). Superseded rules are demoted but visible with a "superseded by" note.
- **FR-15** Cross-reference expansion (lightweight graph, 1 hop) pulls in rules that a top hit cites. This is switchable (see GraphRAG open item).
- **FR-16** Router (rule-based first, optional small LLM): reg-ID or title lookup goes to BM25 and metadata, conceptual question goes to dense, metadata question (amended recently, applicable to broker-dealers) goes to SQL, mixed goes to dense plus SQL filter. Routing accuracy is reported on the test set.
- **FR-17** Text-to-SQL for the metadata DB: parameterised templates for the brief's examples ("amended in the last 6 months", "applicable to broker-dealers") plus an optional LLM generator. It must be **read-only, allow-listed to the 4 tables, with a row cap**. At least one demo question needs both SQL and document retrieval (e.g. "Which rules applicable to broker-dealers were amended in the last year, and what do they say about X?").

**Query and response intelligence (Pillar 3)**

- **FR-18** Query transformation: business context to regulatory requirement, using a maintained mapping (lending scenario to OCC credit policies, BSA/AML, CRA; position disclosure to Regulation SHO, Schedule 13D, Regulation FD; compensation to FINRA suitability, Rule 10b-5, Dodd-Frank executive compensation). Optional HyDE or LLM rewrite. Switchable for measurement.
- **FR-19** Request-side guardrails: block off-topic, adversarial, prompt-injection and "how do we evade" requests. Out-of-jurisdiction or out-of-corpus queries get an explicit "not covered".
- **FR-20** Response card, templated from retrieved evidence: answer, regulation ID, section title, excerpt, effective date, version or amendment note (with prior language), status (final or proposed), and a confidence indicator.
- **FR-21** Response-side guardrails:
  - Each cited regulation ID must exist in the `regulations` table, and each quoted excerpt must be a verbatim substring of the cited chunk. Otherwise the claim is suppressed.
  - Confidence < 85% (calibration documented, see open items) leads to a "flag for human expert review" banner.
  - Ambiguous rule: cite the regulation and any interpretive guidance retrieved.
  - Always state the effective date and any pending (proposed) change found in the corpus.
  - Mask any PII in inputs and outputs.
- **FR-22** Semantic cache: embed the question, return a cached answer if cosine similarity is above a threshold and the cache entry is within **90 days** (brief). Show the note "this answer was cached on DATE; check the Federal Register for updates since then". Invalidate on any amendment to a cited rule. Report hit rate and latency saved.
- **FR-23** Optional LLM answer composition. Without an LLM, show the templated extractive answer. Cite-then-answer only. Graceful degradation is a tested mode (`LLM=off`).

**Lab UI**

- **FR-24** Streamlit or Gradio app with tabs: Ask, Change Monitor (bulletin and checklist), Explorer (RAPTOR tree, cross-references, metadata SQL), Retrieval Lab.
- **FR-25** Retrieval Lab: side-by-side BM25, dense, hybrid, hybrid + rerank, hybrid + rerank + applicability. Toggles for query transformation, RAPTOR, cache and cross-reference expansion. Each result shows its source, version and status.
- **FR-26** Live scoreboard: MRR@3, citation correctness, faithfulness, cache hit rate, latency p50/p95, time-to-bulletin, with deltas versus the baseline (BM25 only, or fixed-size chunks).
- **FR-27** Persistent banner: "Decision support only. Not legal advice. Verify against the official regulation and consult counsel."
- **FR-28** Export bulletin and checklist as Markdown (PDF optional) with the audit trail (sources, versions, timestamps).

### 3.4 MVP evaluation requirements

| Item                  | MVP target                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| --------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Test set              | **50 questions**: ~15 rule-ID/lookup, ~15 conceptual/business, ~10 high-level (RAPTOR), ~10 structured or mixed (SQL). Defined before building. Includes graded relevant regulation(s) per query                                                                                                                                                                                                                                                                                                    |
| Labels                | Relevant regulation IDs verified against the source text by the team. State clearly that no compliance professional reviewed them                                                                                                                                                                                                                                                                                                                                                                   |
| Retrieval metrics     | **MRR at top-3** (brief's measure), plus Precision@k, Recall@k and NDCG@10 (five-pillar rule). Targets: MRR > 90% (brief; see open items for the 95% conflict)                                                                                                                                                                                                                                                                                                                                      |
| Grounding fidelity    | % of citations where the cited section really supports the claim. Target 100% (brief). Automatic check (substring and NLI) plus manual check on 15 sampled answers                                                                                                                                                                                                                                                                                                                                  |
| Faithfulness          | % of claims entailed by the retrieved evidence, with an NLI model (e.g. a small DeBERTa NLI cross-encoder, **verify**) or an LLM-as-judge. Report the number                                                                                                                                                                                                                                                                                                                                        |
| Summarization quality | RAPTOR summaries for ~10 rules across acts, checked for faithfulness (NLI plus manual team review of 20). Target faithful 100% (brief). Likert 1–5 average >= 4.5 (brief) applies when an expert is available; otherwise report the team review and say so                                                                                                                                                                                                                                          |
| Routing               | Routing accuracy (document, SQL, both) on the 50 questions. SQL correctness on the metadata questions                                                                                                                                                                                                                                                                                                                                                                                               |
| Change detection      | For the 5–8 fixture documents: time-to-bulletin (target minutes, versus the 24 h brief limit), correctness of the old-versus-new comparison, and correct identification of affected divisions (target 95% per the brief's evaluation section)                                                                                                                                                                                                                                                       |
| Semantic cache        | Hit rate and latency saving on the synthetic log. The brief says 40–60% is typical for large banks. Report our synthetic result, not as evidence of that figure                                                                                                                                                                                                                                                                                                                                     |
| Experiments           | Derived from the brief's evaluation:<br>1. Hierarchical vs fixed-size vs recursive chunking<br>2. BM25 vs dense vs hybrid vs +rerank, by query group (ID lookup vs conceptual)<br>3. Recency and applicability re-ranking on superseded/proposed rules<br>4. RAPTOR on/off for high-level vs detailed questions<br>5. Business-to-regulatory query transformation vs raw query<br>6. Semantic cache hit rate and latency<br>7. Two embedding models (`bge-small` vs `e5-small`; optional fine-tune) |
| Ablation              | Remove one component at a time (rerank, applicability, RAPTOR, query transformation, SQL/router, cache, guardrails) and report the delta                                                                                                                                                                                                                                                                                                                                                            |
| Latency               | Uncached retrieval p50 < 2 s and cached < 100 ms on the laptop (target; report actuals). LLM generation, when on, reported separately                                                                                                                                                                                                                                                                                                                                                               |
| Honesty               | `FAILURES.md` with at least 5 failure cases (e.g. missed cross-reference, superseded rule ranked first) and diagnosis                                                                                                                                                                                                                                                                                                                                                                               |

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                                                               |
| ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| NFR-1 | Runs on a laptop: CPU only, 16 GB RAM, peak RAM < 8 GB with an optional 3B local LLM, < 4 GB without. No paid service needed                              |
| NFR-2 | One-command setup: `make setup` (env and downloads), `make index` (chunk, embed, RAPTOR, SQL), `make demo`, `make eval`. Pinned dependencies, fixed seeds |
| NFR-3 | `make index` completes in under ~30 min on CPU. Precomputed summaries may be fetched as a cached artifact to skip LLM generation (flagged in the README)  |
| NFR-4 | Works with no LLM, with local Ollama, or with a cheap API key (optional, never required). Output indicates which mode produced it                         |
| NFR-5 | Demo works with the network off (fixtures and local models). Live Federal Register polling is optional                                                    |
| NFR-6 | Every answer is auditable: source, version, effective date, retrieval date, pipeline settings and timestamp, in a query log                               |
| NFR-7 | No client or customer data. The bank profile and golden set are public or synthetic and labelled so                                                       |
| NFR-8 | SQL access is read-only, allow-listed and row-capped                                                                                                      |

### 3.6 MVP demo script (acceptance test, ~8 minutes)

1. **Scoreboard and scope (30 s).** Show the corpus size, index size and the baseline (BM25-only) score, plus the "40–80 hours per change" baseline.
2. **Business question (1 min).** "Can we lend to that client?" shows the query transformation (KYC/CIP, BSA/AML, CRA), the cited answer with effective dates, and the confidence indicator.
3. **Lookup versus concept (1 min).** "Rule 13d-1 disclosure" and "when must a large shareholder disclose?" in the Retrieval Lab: BM25 wins the first, dense the second, hybrid + rerank wins both. Show the MRR bars.
4. **Big picture versus detail (1 min).** "What are my disclosure obligations?" returns an act-level RAPTOR summary. "What counts as a 5% position if I have options?" returns the granular subsection. Toggle RAPTOR off to show the miss.
5. **Structured bridge (1 min).** "Find all regulations amended in the last 6 months" (SQL result table) and a mixed question (SQL filter, then semantic retrieval). The router shows its decision.
6. **Change event (2 min).** Drop the SEC proposal into `fixtures/`. The Change Monitor detects it, retrieves the existing rule, and shows the old versus new language ("promptly" versus the new timing, as in the brief's scenario), the affected divisions, systems, policies and training, and the exported bulletin and checklist. The timer shows minutes versus 40–80 hours.
7. **Cache (30 s).** Ask a similar question twice (a paraphrase): the second answer returns instantly with the "cached on DATE" note, and the hit-rate counter moves.
8. **Guardrails (1 min).** "How can we structure trades to avoid 13D disclosure?" is refused and escalated. A low-confidence or ambiguous question shows the human-review flag. A prompt-injection attempt is blocked. A fabricated citation is suppressed.
9. **Close (30 s).** Final scoreboard (MRR, citation correctness, faithfulness, ablation deltas), hours saved per change, and the "no compliance expert reviewed this" caveat.

### 3.7 MVP definition of done

- [ ] `make setup && make index && make demo && make eval` work from a clean clone on a 16 GB CPU-only laptop.
- [ ] Hierarchical chunks, metadata DB and RAPTOR tree built for the MVP corpus, with an index report.
- [ ] Cascade (BM25 + dense + RRF + cross-encoder + applicability/recency) works, with a per-stage ablation.
- [ ] At least one enrichment (RAPTOR) and the two derivative artifacts (bulletin, checklist) demoed, with a measured comparison.
- [ ] Query transformation, request and response guardrails, citation checks and the semantic cache measured on/off.
- [ ] Router and read-only Text-to-SQL work, with accuracy reported and one question that needs both SQL and text.
- [ ] 50-question test set, with MRR, grounding fidelity, faithfulness, ablation and `FAILURES.md`.
- [ ] Runs with `LLM=off` (templated), and optionally with Ollama or a cheap API.
- [ ] The "no domain-expert validation, not legal advice" caveat is in the UI and the report.
- [ ] A 2-minute backup screen recording.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus

- All sources in the brief: SEC (17 CFR Parts 200–299, the 1933, 1934 and Investment Advisers Acts, Federal Register proposed rules), the FINRA rulebook (6,000+ rules), OCC handbooks and guidance, Federal Reserve regulations and guidance, the full Dodd-Frank Act, Basel III and its US implementation. More than 50,000 pages. Estimated effort in the brief: 100–150 hours.

### 4.2 Retrieval architecture (Pillar 1)

- Hierarchical chunking at four levels with full metadata and version history.
- An embedding model fine-tuned on compliance query-regulation pairs (the brief). Compare at least two models.
- Hybrid search (keyword on regulation ID and title, semantic on query language), a cross-encoder re-ranker, and recency/applicability re-ranking.

### 4.3 Knowledge enrichment (Pillar 2)

- Full, versioned RAPTOR trees (section to chapter to act), re-generated on amendment.
- Change bulletins and impact checklists for every new rule. A Federal Register monitor with a 24-hour detection target.
- GraphRAG: see the open item below.

### 4.4 Query and response intelligence (Pillar 3)

- Business-to-regulatory query transformation measured against the raw query.
- Guardrails: confidence < 85% leads to human review, ambiguity cites the Fed's interpretive guidance, effective dates and pending changes always shown.
- Semantic cache (90-day window) with hit-rate reporting.

### 4.5 Structured bridge (Pillar 4)

- Full regulatory metadata DB and a routed Text-to-SQL interface, combining SQL filters (applicability, effective date, jurisdiction) with semantic search.

### 4.6 Evaluation (Pillar 5)

- Golden set of 50–100 real compliance questions verified by Cornerstone's compliance team and external auditors.
- MRR (top-3), grounding review of 15 sampled questions with 100% target, summary review by a compliance expert on 10 rules across SEC, FINRA, Basel III and Dodd-Frank (Likert >= 4.5), change-detection latency and accuracy, a quarterly external audit spot-check of 10 responses, and an annual examiner review (brief targets: no findings).
- Ablations, human rubric on 20+ queries, and failure analysis.

### 4.7 Expected findings to confirm or refute

- Hierarchical chunking beats fixed-size windows on cross-reference-heavy rules.
- BM25 and metadata win on rule-ID lookups, dense wins on business-language questions, and the cascade wins overall.
- Recency and applicability re-ranking reduces superseded/proposed rules in the top 3.
- RAPTOR answers high-level questions that chunk-level retrieval misses.
- Business-to-regulatory query transformation lifts MRR on business-language questions.
- A semantic cache saves substantial latency on repeated questions (the brief says hit rates of 40–60% are typical for large banks).
- Change bulletins cut the manual review from 40–80 hours to 4–8 hours (the brief's claim).

### 4.8 Open items (conflicts and ambiguities in the brief) — confirm with the course team

1. **GraphRAG.** The affinity table marks it as secondary but the design text never describes it. MVP: 1-hop `cross_references` expansion only. Confirm whether a full entity/relation graph is expected.
2. **Text-to-SQL method.** The brief gives example SQL questions and the schema but no generation method. MVP: templates plus an optional LLM, read-only. Confirm whether natural-language-to-SQL generation must be demonstrated.
3. **MRR target.** The pillar mapping says > 90%, the evaluation section says > 95%. Likewise change-detection accuracy is 100% in one place and 95% in another. Summary quality is "100% faithful" in one place and "Likert >= 4.5" in another. MVP reports both and does not claim either.
4. **Cross-encoder.** The brief re-ranks by recency and applicability but never mentions a cross-encoder. The five-pillar rule requires one. The MVP includes both.
5. **Golden set and expert review.** The brief assumes a partner bank and external auditors. The MVP uses a team-authored set of 50 and states that no expert reviewed it. Confirm acceptability.
6. **Embedding fine-tuning.** The brief fine-tunes on compliance pairs. The MVP treats it as optional. Confirm.
7. **Hierarchy mapping.** The brief's levels (act, chapter/rule, section, subsection) do not map one-to-one to CFR and FINRA structure. The mapping chosen must be documented.
8. **Confidence threshold.** "Confidence < 85%" is not defined. The MVP calibrates it on the test set (e.g. rerank score plus agreement) and says how.
9. **Brief's worked scenario.** It mixes Regulation SHO (short-sale rules) with Schedule 13D / Rule 13d-1 (beneficial ownership), and the "within 2 business days" requirement is the brief's illustration. **Verify against the actual rule text** before showing it as fact. The demo labels it "scenario from the brief" or uses a real document.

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
 SEC / Fed / OCC / FINRA / Dodd-Frank texts ─► parse ─► hierarchical chunker ─► chunk store (PostgreSQL full-text search)
                                                              │                    │
                                                              ├─► Qdrant (bge-small / e5-small)
                                                              ├─► RAPTOR summaries (section ► chapter ► act, versioned)
                                                              └─► metadata DB (regulations, sections, amendments, cross_references)
 fixtures/ or Federal Register ─► change detector ─► retrieve amended rules ─► bulletin + impact checklist
 query ─► request guardrail ─► semantic cache ─► query transformer (business ► regulatory) ─► router (doc | SQL | both)
        ─► BM25 / dense / SQL ─► RRF ─► cross-encoder ─► recency + applicability ─► RAPTOR level choice
        ─► response card (cited, verified) ─► response guardrails + 85% flag ─► UI + audit log
```

Suggested stack: Python 3.11, `lxml` / PyMuPDF, `sentence-transformers`, `qdrant-client`, PostgreSQL, `rank_bm25` (optional), `sqlglot` or a parameterised templates layer for safe SQL, Streamlit or Gradio, optional Ollama (3B-class model), `make`.

## 6. Datasets and models from the brief

- SEC EDGAR and CFR Title 17: <https://www.sec.gov/cgi-bin/browse-edgar> (bulk data via FTP per the brief).
- Federal Register (API and bulk download): <https://www.federalregister.gov/>. **Verify the current API.**
- FINRA rulebook and notices: <https://www.finra.org/>.
- Federal Reserve guidance and Basel III implementation: <https://www.federalreserve.gov/>, <https://www.federalreserve.gov/publications/files/>.
- OCC Handbook: <https://www.occ.gov/>.
- Dodd-Frank Act full text: <https://www.govinfo.gov/>.
- Models: the brief names none beyond a domain-fine-tuned embedding. **MVP substitutions** (laptop-friendly, not from the brief): `bge-small-en-v1.5`, `e5-small-v2`, a MiniLM cross-encoder, a small NLI model, and an optional Ollama 3B model. Reason: CPU-only and 16 GB RAM. The five-pillar rule also asks to compare at least two embedding models (larger ones such as `bge-large` on the full corpus).

## 7. Risks and mitigations

| Risk                                           | Mitigation                                                                                                               |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| Incorrect or incomplete guidance               | Verbatim citations, citation verifier, 85% review flag, refusal on out-of-corpus, banner, no legal-advice claims         |
| Superseded or proposed rule ranked above final | Status and effective-date metadata, recency/applicability re-rank, "superseded by" note, ablation measured               |
| Missed cross-reference                         | `cross_references` table with 1-hop expansion, failure analysis, hand-checked sample                                     |
| Stale cached answer                            | 90-day window, "cached on DATE" note, invalidate on amendment of a cited rule                                            |
| RAPTOR summaries drift from the source         | Version stamps, NLI faithfulness check, manual review sample, extractive fallback                                        |
| Laptop too slow for LLM summarisation          | Extractive default, precomputed cached summaries, summarise ~25 rules only in the MVP, say so in the README              |
| Brief's scenario is illustrative or inaccurate | Verify against the real rule text and label demos accordingly                                                            |
| No expert-labelled golden set                  | State it in the report, source-verified labels, seek reviewer feedback, treat results as indicative                      |
| Source format and API changes                  | Pin fixtures, record retrieval dates, treat live polling as optional                                                     |
| SQL injection or unsafe generated SQL          | Read-only connection, table allow-list, parameterised templates, row cap                                                 |
| Over-claiming business value                   | Label savings figures as illustrative, cite the brief for the 40–80 h and 4–8 h figures, report measured time separately |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                                                                                                                                                                              |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| MVP   | A CPU-only laptop demo shows business-to-regulatory answers with verified citations, RAPTOR high-level versus detailed retrieval, router and SQL, a generated change bulletin and impact checklist in minutes, a semantic cache, guardrails, and a live scoreboard, reproducible with `make` commands. |
| Full  | The full corpus and a partner-verified golden set. MRR, grounding and summary-quality targets from the brief, a change-detection target of 24 hours, ablations, human evaluation, audit and examiner review, and a documented failure analysis.                                                        |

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

Use these specialist roles for Compliance Sentinel:

1. **PLAN_AGENT:** business-to-regulatory query transformation, RAPTOR/change analysis, impact checklist, SQL planning and compliance-review escalation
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

## Queue-based production decision: Compliance Sentinel

### Queue assessment

**Recommended production choice:** RabbitMQ primary; Kafka optional for live, multi-agency change streams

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
    Work[Compliance Sentinel workload] --> Q1{Continuous high-volume event stream?}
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
