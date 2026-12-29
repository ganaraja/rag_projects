# The Newsroom Verifier — Requirements

Source: `rag-capstone-projects.pdf`, printed pp. 129–138 (PDF pp. 131–140), "The Newsroom Verifier". Cross-cutting rules come from the "Five Pillars" chapter (PDF pp. 6–12).
Scope in the brief: **claim decomposition, multi-hop retrieval, entity disambiguation, temporal reasoning, and structured lookup** over U.S. federal legislative voting and policy claims. The brief **includes**:

- **GraphRAG** (primary enrichment): politician, bill, vote, claim and evidence nodes.
- **RAPTOR**, applied as thematic clusters of bills with cluster summaries.
- **Text-to-SQL** over `bills`, `votes`, `vote_descriptions`.

The brief does **not** describe derivative artifacts (the pillar table marks them as secondary). The brief **excludes** nothing outright, but it gives no cross-encoder re-ranker, no embedding-model comparison, no semantic cache and no ablation design. Section 4.8 lists these gaps as open items.

> **Editorial notice:** this is a research and education prototype. It is **not a publishing tool**. Any verdict must be reviewed by a human editor before publication. The system never replaces editorial judgment.

---

## 1. Vision

A journalist has a candidate claim, for example "Senator Smith voted against every infrastructure bill in the last decade." The system must:

1. **Decompose** the claim into atomic sub-claims: scope ("every"), subject (which Smith), action ("voted against"), temporal scope ("last decade"), and domain scope (what counts as "infrastructure").
2. **Confirm** its reading with the user ("I understand this claim to mean ... Is that correct?") before retrieving.
3. **Retrieve** the evidence: bills in the category, the politician's vote on each bill, and bill metadata and categorisation.
4. **Aggregate** and **analyse gaps**: counts, patterns, and an explicit list of bills with no vote record found.
5. **Return** a graded verdict with an evidence chain (bill, category and its basis, vote, source, link), not a binary true/false.

The brief's worked example: 9 bills categorised as infrastructure (2015–2024), 7 votes against and 2 for, so the verdict is MOSTLY FALSE and a fairer headline is "Senator Smith's Mixed Record on Infrastructure". The newsroom editor decides: publish as stated, correct, or run a full fact-check story.

The burden of proof is **asymmetric**. "Voted for X" needs one record. "Never voted for infrastructure bills" needs complete coverage. A missing record must be reported as missing, never read as "did not vote".

**Representative queries (acceptance anchors, from the brief):**

1. "Senator Smith voted against every infrastructure bill in the last decade."
2. "How many bills did Senator Smith vote against?" (the brief's SQL example)
3. "What bills on healthcare did Senator Smith support?"
4. "Senator Smith never voted for healthcare bills."
5. "What is Senator Smith's overall position on infrastructure?" (needs RAPTOR / graph context, not just tallies)
6. Disambiguation: "Senator Smith" resolves to Tina Smith (D-MN, 2018–present) or Lamar Smith (R-TX, 2009–2021) in the brief's example. **Verify**: Lamar Smith served in the House, not the Senate, and his tenure is longer than stated.
7. Temporal scope: a claim "during Biden's presidency" maps to 01/20/2021–present. A claim comparing two politicians must use the same scope for both.

## 2. Users and Constraints

| Item            | Requirement                                                                                                                                                            |
| --------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Primary user    | Newsroom editor or fact-checker deciding "publish as stated / correct / full fact-check"                                                                               |
| Working mode    | Deadline pressure. Output is **on the record**: a wrong published verdict is a credibility incident                                                                    |
| Standard        | "Bulletproof", not "useful". Recall matters more than speed: missing a relevant bill can flip a verdict                                                                |
| Ambiguity       | The system must surface ambiguity (what is "infrastructure"?), temporal scope, and name collisions, and ask before proceeding                                          |
| Uncertainty     | If a record is not found, say so. Never infer "voted no" from absence. Never claim "never voted Yes" when any records are missing                                      |
| Traceability    | 100% of verdicts traceable to sources, with a clickable or citable official record                                                                                     |
| Claim isolation | One verdict per claim, each with its own evidence chain. Never aggregate several claims into one verdict                                                               |
| Output          | Graded verdict (True, Mostly True, Mixed, Mostly False, False, as in PolitiFact) plus a confidence level and the evidence chain. See open item 4.8-1 on "unverifiable" |

---

## 3. MVP (laptop-demoable, investor and customer ready)

### 3.1 MVP goal

A 5–10 minute live demo on **one laptop (CPU only, 16 GB RAM, no GPU, no paid service)** over a scaled-down but real slice of Congress data. The audience should see:

1. A claim is typed and **decomposed live** into sub-claims. The system asks one clarifying question (scope or entity).
2. A graded verdict with a full **evidence chain** appears in seconds. Each vote links to the official record, and gaps are listed explicitly.
3. The system **refuses to overreach**: with a missing record it says "Voted No on X of Y bills found; Y+ records missing" and downgrades confidence.
4. A live **scoreboard** shows the cascade, enrichment and guardrails each earning their place: bill-recall, verdict agreement, false-negative rate and traceability, with ablations.
5. A **business value metric**: minutes of manual research saved per claim, against a stated manual baseline (state the assumption; measure it with a team member on 5 claims).

Without an LLM the system still works: a rule-based decomposer and templated verdicts run offline. An optional local LLM (Ollama, e.g. a 3B–8B instruct model, **verify** it fits 16 GB CPU) or a cheap API improves decomposition and narrative. The system degrades gracefully (see NFR-2).

### 3.2 MVP data scope

| Item                | MVP                                                                                                                                                                                                                                             | Full capstone                                                            |
| ------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| Congresses          | **117th Congress (2021–2022), Senate** only                                                                                                                                                                                                     | 115th–118th (2017–2024), House and Senate. See open item 4.8-2           |
| Politicians         | ~105 senators who served in the 117th Congress (name, party, state, tenure, committees)                                                                                                                                                         | 535 members, plus presidential candidates and cabinet members            |
| Bills               | **~4,000 bills** with title, sponsor, status, CRS policy area, legislative subjects and CRS summary: all bills with a Senate roll-call vote, all enacted laws, plus a random sample of introduced bills. Targets are approximate, verify counts | ~50,000 bills across four Congresses (brief figure, **verify**)          |
| Bill full text      | Sectioned full text for **~300 bills** (those with floor votes in policy areas such as transportation, health, defense, energy). Very large bills are capped at the first N sections, N to be recorded                                          | All full text                                                            |
| Votes               | Senate roll-call votes of the 117th (a few thousand vote rows per few hundred roll calls, ~35k+ politician-vote rows, **verify**). Each roll call is mapped to a bill and a vote type (passage, cloture, amendment)                             | All votes, both chambers                                                 |
| Fact-check corpus   | **~300 published fact-checks** (claim, verdict, evidence, reasoning) if licence permits, otherwise a permitted open substitute. See open item 4.8-3                                                                                             | 1,000+ PolitiFact fact-checks and Snopes, via partnership                |
| Statements/speeches | ~300 attributed statements (from the fact-check corpus and a small set of speeches or press releases, **source to confirm**)                                                                                                                    | Speeches, articles and op-eds at scale                                   |
| Synthetic claims    | **100 synthetic claims** with ground truth computed from the vote DB (brief: 500)                                                                                                                                                               | 500 synthetic claims                                                     |
| Test set            | **50 claims** (40 synthetic from DB truth, 10 hand-written ambiguous or adversarial)                                                                                                                                                            | 100 claims with published fact-check verdicts, plus 50+ retrieval claims |

Source data is downloaded by script, not committed. A **frozen snapshot** (PostgreSQL file plus index) is built once so the demo does not depend on live APIs. Check API terms and licences (Congress.gov API key is free via api.data.gov; PolitiFact scraping needs permission per the brief). Record the data pull date.

### 3.3 MVP functional requirements

**Ingestion and chunking**

- **FR-1** Fetch bills, members and roll-call votes from Congress.gov API and/or GovTrack bulk data, and Senate votes if needed (Section 6). Normalise to PostgreSQL and JSONL. Record the pull date and source per row.
- **FR-2** Build the relational schema from the brief: `bills(bill_id, title, sponsor_id, introduction_date, passage_status, crs_topics)`, `votes(vote_id, politician_id, bill_id, vote, vote_date)`, `vote_descriptions(vote_id, roll_call_number, vote_title, amendment_details)`. Add the tables the brief's queries imply but do not define: `politicians(id, name, party, state, tenure_start, tenure_end, chamber)`. Add a `categories` table with `basis` (official CRS | inferred) so provenance is kept.
- **FR-3** Vote values are stored as `Yes | No | Abstain | Present | Not Voting`. The brief lists both "Not Present" and "Present". **Absence of a row is never treated as a vote** (see FR-20).
- **FR-4** Chunk bill text by **legislative structure** (title, section, subsection), not by fixed token windows. Each chunk keeps the bill id, section path and enactment status. Bill summaries and metadata form one chunk per bill.
- **FR-5** Chunk statements and fact-checks by their natural units: claim, verdict, evidence paragraph, reasoning paragraph.
- **FR-6** Chunk metadata: `chunk_id`, `doc_type` (bill_text | bill_summary | statement | fact_check), `bill_id`, `congress`, `section_path`, `source_url`, `date`, `category_basis`.

**Indexing**

- **FR-7** BM25 index (PostgreSQL full-text search or `rank_bm25`) over bill chunks and statements.
- **FR-8** Dense index (Qdrant) using a small local model (`bge-small-en-v1.5` or `e5-small`, CPU). A second model (e.g. `all-MiniLM-L6-v2`) is compared as required by the pillar rules. Embeddings are cached on disk.
- **FR-9** Knowledge graph (GraphRAG, MVP form) built in NetworkX or PostgreSQL from the structured data and a small set of extracted statements:
  - Nodes: Politician, Bill, Vote, Claim, Evidence.
  - Edges: `PoliticianMakesStatement`, `StatementClaimsBill`, `PoliticianVotesOnBill`, `BillCategorizedAs`, `EvidenceSupports` / `EvidenceContradicts`.
  - Vote and bill edges are built **deterministically from the DB**. Only statement-to-bill links use extraction (regex plus dense match, optional LLM). Report extraction precision on a 50-edge sample.
- **FR-10** RAPTOR-style thematic clusters: group bills by CRS policy area and legislative subjects, plus a keyword/embedding cluster for "infrastructure". Each cluster gets a summary containing **computed** voting patterns (party split, per-senator tallies from SQL) and a short narrative (templated, or LLM if available). The brief's cluster example: "Senator Smith voted yes on 2 of 3 infrastructure bills ...".
- **FR-11** The index build reports size, time and chunk count, and fails on budget breach (NFR-3).

**Retrieval pipeline**

- **FR-12** Claim decomposition (see FR-18) produces a **structured plan**: subject, action, quantifier, temporal scope, domain scope, and the retrieval steps.
- **FR-13** Entity disambiguation: candidate generation by full, partial and nickname match; ranking (current members first, historical lower); a clarifying question when ambiguous, such as "Did you mean Senator X (party-state, tenure) or Senator Y?". The MVP demo uses a real pair in the 117th Senate (for example two senators sharing a surname, **verify**).
- **FR-14** Bill finding (semantic layer): BM25 plus dense search for the domain term (e.g. "infrastructure"), RRF fusion, top-50 bills within the scope. Ranked by relevance and recency.
- **FR-15** Categorical verification: for each candidate bill, fetch CRS policy area, legislative subjects and summary. Label membership **official** (CRS field matches) or **inferred** (keyword or embedding match). Disputed or weak categorisation is flagged and penalised.
- **FR-16** Hybrid re-ranking, per the brief: combine the semantic score with a **structural confidence** score (official category assignment beats inferred), then apply a CPU cross-encoder (`cross-encoder/ms-marco-MiniLM-L-6-v2`, **verify** name) over the top 50. Report the precision lift.
- **FR-17** Structured retrieval (vote lookup): parameterised SQL over `votes` for `politician_id` and the bill set. Returns exact records. Text-to-SQL (FR-23) is used for ad hoc questions, but verdict computation uses vetted parameterised queries.

**Query and response intelligence**

- **FR-18** Claim decomposition, with **two backends**:
  - rule-based: quantifier detection (every, most, some, none), temporal phrases (decade, Congress, presidency, year), domain term, entity extraction;
  - optional LLM (Ollama or API), with the output **validated against a JSON schema** and checked by the rules.

  The result is shown to the user for confirmation.

- **FR-19** Semantic expansion and ambiguity surfacing: list the interpretations of the action (`No` only; `never Yes`; abstain or absent counted?) and the default scope (last 10 years, or the politician's tenure). The user picks or accepts the default. Each interpretation yields its own verdict and the UI shows the difference.
- **FR-20** Gap analysis: for the bill set B and politician P, list bills with no vote record. Distinguish "bill never reached a floor vote" from "record not found in available data". Sentence templates are fixed: "Voted No on X of Y bills found; Y+ records missing."
- **FR-21** Temporal reasoning: parse and normalise scopes ("last decade", "in Biden's presidency", "his entire tenure"). Intersect them with each politician's tenure. Reject out-of-corpus scopes with a clear message (the MVP covers only the 117th Senate).
- **FR-22** Query transformation: decomposition into sub-queries plus a step-back or HyDE-style rewrite of the domain term ("infrastructure" to roads, bridges, broadband, water, transit). It must be switchable for measurement against the raw query.
- **FR-23** Text-to-SQL: natural-language question to SQL for the brief's examples ("How many bills did Senator Smith vote against?"). The MVP uses the schema-prompted local LLM **or** a template library for fallback. Safeguards: read-only connection, allow-list of tables, no `LIKE '%name%'` entity matching (resolve ids through FR-13 first, because the brief's example is ambiguous), a row limit and the executed SQL shown to the user.
- **FR-24** Router: classify the question as `document`, `structured`, or `both`, with a rule-based first pass and an optional LLM. Report accuracy on a labelled set (3.4). Include at least one question needing both (for example "Which bills did Senator X oppose that include privatisation provisions?", combining votes with bill text).
- **FR-25** Request-side guardrails: block off-topic, adversarial, prompt-injection and non-checkable queries (opinions, predictions, content outside the corpus), and queries asking the system to fabricate a verdict.
- **FR-26** Verdict generator: **deterministic rules** map the computed counts and gaps to a graded verdict and a confidence level. The narrative explains the verdict using only the evidence chain. The brief's example output format (claim, sub-claims, verdict, evidence) is the template.
- **FR-27** Evidence chain, per bill, in the brief's format: bill id and title, category and its basis, vote (value, date, chamber), source (roll call number), link, and notes (for example "died in committee, no floor vote").
- **FR-28** Response-side guardrails:
  - every number in the verdict equals the SQL result (checked programmatically);
  - every sentence carries a citation to a chain entry;
  - never state "never voted Yes" while records are missing;
  - when a bill's category is inferred, say so; when it is wrong (for example, a defence bill), correct it and re-evaluate;
  - one verdict per claim;
  - refuse to publish a verdict if the confidence is below a threshold, and recommend human review.
- **FR-29** Faithfulness check: an NLI model (**verify** the small CPU NLI cross-encoder) or rule-based entailment of each narrative sentence against the evidence chain, plus the numeric check from FR-28. Report the grounded-response percentage.

**Lab and UI**

- **FR-30** Streamlit or Gradio app. Panels: claim input, decomposition confirmation, entity picker, verdict card with evidence chain table, gaps list, executed SQL, and a "why this verdict" trace.
- **FR-31** Retrieval lab: side-by-side bill finding with BM25, dense, hybrid, hybrid + structural re-rank and hybrid + cross-encoder, showing recall on the labelled claim.
- **FR-32** Scoreboard tab with live metrics (3.4), ablation toggles (decomposition, query transform, graph/RAPTOR, re-rank, guardrails, SQL) and a before/after delta.
- **FR-33** Graph and cluster view: a small subgraph of the claim (politician, bills, votes, statements) and the RAPTOR cluster summary for "overall position" questions.
- **FR-34** An "assumptions" panel: scope, data pull date, corpus coverage, and the list of what the system could not verify.

### 3.4 MVP evaluation requirements

Metrics are defined before building. Brief targets are kept; MVP scale-downs are marked.

| Item                        | MVP target                                                                                                                                                                                                                                                                                                                                                                                        |
| --------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Test set                    | **50 claims** (brief asks for 50 for retrieval completeness; 100 for verdicts). 40 synthetic from DB truth, 10 hand-written ambiguous or adversarial. Held out from tuning. Stretch to 100                                                                                                                                                                                                        |
| Decomposition quality       | Two team members review **30** decomposed claims (brief: 100 by expert annotators). Inter-annotator agreement target ≥ 0.87 (brief). State it was not expert-labelled                                                                                                                                                                                                                             |
| Retrieval completeness      | **Recall of the relevant bill set ≥ 0.95** on the 50 claims (brief). Also report P@k, MRR, NDCG for bill finding                                                                                                                                                                                                                                                                                  |
| Categorisation accuracy     | Team-labelled sample of **150 bills** (brief: 500 by experts). Precision ≥ 0.92, recall ≥ 0.88 (brief)                                                                                                                                                                                                                                                                                            |
| Verdict correctness         | Agreement with the computed ground truth on synthetic claims, and with published verdicts on the fact-check subset (brief: ≥ 0.90 on 100 claims)                                                                                                                                                                                                                                                  |
| Evidence-chain auditability | **100%** of verdicts fully traceable (brief)                                                                                                                                                                                                                                                                                                                                                      |
| False-negative rate         | False claims rated True or Mostly True **< 1%** (brief). With 50 claims this is a single-case resolution, so report the count and a confidence interval                                                                                                                                                                                                                                           |
| Router accuracy             | A labelled set of 40 questions (structured / document / both). Report accuracy and confusion matrix                                                                                                                                                                                                                                                                                               |
| Entity disambiguation       | Accuracy on name-collision cases, plus the clarification-ask rate                                                                                                                                                                                                                                                                                                                                 |
| Faithfulness                | Percentage of narrative sentences entailed by the evidence chain (NLI), plus 100% numeric match to SQL                                                                                                                                                                                                                                                                                            |
| Human evaluation            | 20+ queries, rubric 1–5 for correctness, completeness, clarity, citation quality                                                                                                                                                                                                                                                                                                                  |
| Experiments                 | 1. Embedding models: two compared on bill finding<br>2. BM25 vs dense vs hybrid vs hybrid + structural + cross-encoder<br>3. Query transformation on/off<br>4. GraphRAG and RAPTOR on "overall position" and multi-hop questions vs chunk-only retrieval<br>5. Text-to-SQL and template SQL accuracy; router on/off<br>6. Chunking: fixed vs structure-aware on statement and bill-text retrieval |
| Ablation                    | Remove one component at a time (decomposition, query transform, re-ranking, graph/RAPTOR, SQL bridge, guardrails). Report the delta in recall, verdict agreement and false-negative rate                                                                                                                                                                                                          |
| Latency                     | Retrieval and verdict in **< 3 s** on the laptop without an LLM (rules + templates). With a local LLM report the figure (expected tens of seconds, **verify**)                                                                                                                                                                                                                                    |
| Business value              | Minutes saved per claim: measured manual baseline (team member, 5 claims) vs system time, with the assumptions stated                                                                                                                                                                                                                                                                             |
| Honesty                     | `FAILURES.md` with at least 5 failure cases, including at least one missed bill, and the diagnosis                                                                                                                                                                                                                                                                                                |

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                                                                  |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| NFR-1 | Runs on one laptop: CPU only, 16 GB RAM, no GPU. Peak RAM during indexing < 8 GB, at query time < 6 GB with a small local LLM, < 3 GB without                |
| NFR-2 | Graceful degradation: no LLM leads to rule-based decomposition and templated verdicts; no network leads to the frozen snapshot. The UI shows the active mode |
| NFR-3 | Budgets: full index build < 20 minutes on CPU from the snapshot, snapshot plus indexes < 3 GB on disk. Checked at build time                                 |
| NFR-4 | One-command setup (`make setup`, `make index`, `make demo`, `make eval`), pinned dependencies, fixed seeds, no paid service required                         |
| NFR-5 | Every output is auditable: source, record id, pull date, code version, the SQL executed, and the model used                                                  |
| NFR-6 | Deterministic verdicts: the same claim and scope produce the same verdict. The LLM never decides the verdict                                                 |
| NFR-7 | No personal data beyond public officials' public records. Query logs stay local                                                                              |
| NFR-8 | Politically neutral: no editorialising, equal treatment across parties. Report per-party error rates as a bias check                                         |

### 3.6 MVP demo script (acceptance test, 5–10 minutes)

1. **Frame (30 s).** "A false verdict in print is a credibility incident." Show the scoreboard header: corpus size (bills, votes, statements), index size, RAM.
2. **Decompose.** Type a quantified claim, such as "Senator [X] voted against every infrastructure bill in the last two years." The sub-claims appear: scope, subject, action, modality, temporal scope. The system asks to confirm the reading.
3. **Disambiguate.** Use a surname shared by two senators in the 117th Senate. The system asks which one, with party, state and tenure.
4. **Verdict with chain.** The graded verdict appears (the example brief output: MOSTLY FALSE with N against, M for). Open the evidence chain: each bill, category with basis (official or inferred), vote, roll call, link. Show the executed SQL.
5. **Honest gaps.** A bill with no floor vote appears under gaps: "Voted No on X of Y bills found; Y+ records missing." The verdict confidence is downgraded and the system will not say "never voted Yes".
6. **Ambiguous scope.** Toggle the interpretation of "voted against" (No only vs no Yes) and show the verdicts change. This is the ambiguity the editor must decide.
7. **Big picture.** "What is Senator [X]'s overall position on infrastructure?" returns the RAPTOR cluster summary with party split and supporting statements, which chunk-only retrieval cannot do (show the comparison).
8. **Guardrails.** Ask for a verdict on an out-of-corpus claim, an opinion, or a prompt injection. The system refuses or says "unverifiable". Try forcing it to say "never voted Yes" and show it is blocked.
9. **Scoreboard.** Bill-recall, verdict agreement, false-negative rate, traceability 100%, router accuracy. Toggle ablations live to show the drop in recall and in verdict agreement. Close on the business metric (minutes saved per claim).

### 3.7 MVP definition of done

- [ ] `make setup`, `make index`, `make demo`, `make eval` work from a clean clone on a 16 GB CPU laptop. Frozen snapshot included or downloadable by script.
- [ ] 117th Senate subset loaded: ~105 senators, ~4,000 bills, roll-call votes, ~300 sectioned bill texts, fact-check corpus.
- [ ] Decomposition with confirmation, entity disambiguation, temporal scoping, gap analysis and graded verdicts all demoed.
- [ ] Cascade (BM25 + dense + RRF + structural re-rank + cross-encoder), GraphRAG, RAPTOR clusters and Text-to-SQL router all working, each ablatable.
- [ ] Request and response guardrails, citations, and a numeric/NLI faithfulness check implemented. Verdicts 100% traceable.
- [ ] 50-claim test set, router set, categorisation sample and the six experiments reported with tables, charts and conclusions.
- [ ] `FAILURES.md`, and the caveats (not expert-labelled, partial corpus, not a publishing tool) documented.
- [ ] A 2-minute backup screen recording.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus

- Politicians (535 members, plus presidential candidates and cabinet members), bills from the 115th–118th Congresses (2017–2024), individual votes, CRS classifications, full bill text, fact-check verdicts (PolitiFact, Snopes) and news articles and speeches containing the claims.

### 4.2 Retrieval architecture (Pillar 1)

- Three layers from the brief: semantic bill finding (BM25 + dense, top-50 from the relevant Congresses), structured vote lookup (relational), categorical retrieval (CRS metadata), then hybrid re-ranking that penalises weak or disputed categories.
- Multi-hop evidence chaining with gap surfacing and multiple categorisations for disputed bills.
- Structure-aware chunking of bill text. At least two embedding models compared. A cross-encoder lift reported.

### 4.3 Knowledge enrichment (Pillar 2)

- **GraphRAG (primary):** politician, bill, vote, claim and evidence nodes, with the relations in FR-9. Show multi-hop questions answered that vector search alone cannot.
- **RAPTOR (thematic clusters):** cluster summaries with voting patterns and cited positions, as in the brief's example.
- Derivative artifacts are not described in the brief. A natural option is per-bill one-page cards or per-politician position briefs. See open item 4.8-5.

### 4.4 Query and response intelligence (Pillar 3)

- Claim decomposition (linguistic parsing, semantic expansion, ambiguity surfacing), validated by the user before retrieval.
- Guardrails from the brief: never "never voted Yes" when records are missing; distinguish official from inferred categories; correct miscategorised bills; one verdict per claim.
- Faithfulness score (LLM-as-judge or NLI) in addition to evidence-chain auditability.

### 4.5 Structured bridge (Pillar 4)

- Text-to-SQL over `bills`, `votes`, `vote_descriptions` and `politicians`. The brief's examples use `LIKE '%Smith%'`, which is unsafe for entity resolution; the build resolves ids first.
- Router accuracy on a test set. At least one question needing both structure and text.

### 4.6 Evaluation (Pillar 5)

- Brief metrics: decomposition agreement ≥ 0.87 on 100 claims; bill recall ≥ 0.95 on 50 claims; categorisation precision ≥ 0.92 and recall ≥ 0.88 on 500 bills; verdict agreement ≥ 0.90 on 100 PolitiFact-verdict claims; 100% traceability; false-negative rate < 1%.
- Pillar rules: 50+ held-out retrieval queries, P@k, R@k, MRR, NDCG, a faithfulness score, human evaluation on 20+ queries, ablation by component, and a failure analysis.

### 4.7 Expected findings to confirm or refute

The brief does not state expected findings. Hypotheses to test:

- Decomposition plus confirmation raises recall of the relevant bill set above raw-query retrieval.
- Structured SQL lookup beats text retrieval for vote questions; dense retrieval wins on bill finding by concept.
- Hybrid with structural confidence reduces miscategorised bills in the verdict.
- Cluster summaries answer "overall position" questions that chunk-level retrieval misses.
- Strict gap guardrails lower false negatives at a cost in "unverifiable" verdicts.

### 4.8 Open items to confirm with the course team

1. **Verdict scale.** The brief lists PolitiFact's five labels but also demands "if the system cannot find a voting record, it says so". Confirm whether an `Unverifiable / Insufficient evidence` label is allowed. The MVP adds it.
2. **Date range conflict.** The brief says 115th–118th Congresses (2017–2024) but its examples use 2015–2024 (which includes the 114th). Confirm the range. The MVP uses the 117th Senate only.
3. **Fact-check corpus access.** PolitiFact data needs permission (brief). Confirm an acceptable substitute (for example the public LIAR dataset, not in the brief; verify licence) for the MVP.
4. **Speeches and articles.** The brief lists them as a corpus type but names no source. Confirm one (for example the Congressional Record or press releases).
5. **Derivative artifacts and RAPTOR.** The brief uses RAPTOR as thematic clustering rather than hierarchical summarisation. Confirm this meets Pillar 2. Confirm whether a derivative-artifact view is required.
6. **Re-ranking.** The brief's hybrid re-ranking is semantic plus structural confidence; the pillar rules require a cross-encoder or LLM re-ranker. The MVP includes both.
7. **Text-to-SQL.** The brief's SQL examples reference a `politicians` table that is not in its schema and use `LIKE '%Smith%'`. Confirm whether templated SQL after entity resolution counts as Text-to-SQL. The MVP supports both.
8. **Semantic cache** is optional (marked "—" in the pillar table). Not in the MVP.
9. **Brief facts to verify.** The Infrastructure Investment and Jobs Act is cited as H.R. 3684 and Senate Roll Call #260, vote date 08/10/2021 (verify the roll call number). Lamar Smith's chamber and tenure. Whether CRS has an "Infrastructure" topic (Congress.gov policy areas may lack one; verify). The "50,000 bills across four Congresses" figure. ProPublica Congress API availability (verify; it may no longer be open to new users).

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
 Congress.gov / GovTrack / Senate votes ─► ingest ─► PostgreSQL: politicians, bills, votes,
                                                      vote_descriptions, categories
 bill text ─► structure-aware chunker ─► chunk store (PostgreSQL full-text search) + Qdrant (small embeddings)
 fact-checks / statements ─► chunker ─► same stores
 graph builder (DB edges + extracted statement links) ─► NetworkX/PostgreSQL graph
 RAPTOR clusters (policy area + subjects) ─► cluster summaries (computed tallies + narrative)

 claim ─► request guardrail ─► decomposer (rules | LLM) ─► user confirmation
       ─► entity disambiguation ─► temporal scoping ─► router (document | structured | both)
       ─► bill finder: BM25 + dense ─► RRF ─► structural-confidence re-rank ─► cross-encoder
       ─► category verification ─► SQL vote lookup (parameterised / Text-to-SQL)
       ─► graph + cluster context ─► aggregate ─► gap analysis
       ─► deterministic verdict + evidence chain ─► response guardrails + faithfulness ─► UI
```

Suggested stack: Python 3.11, PostgreSQL, `sentence-transformers` (CPU), `qdrant-client`, `rank_bm25` or PostgreSQL full-text search, NetworkX, `scikit-learn` (clustering), a CPU cross-encoder, an optional NLI model, Streamlit or Gradio, optional Ollama, `pytest`, `make`.

## 6. Datasets and models from the brief

- Congress.gov API: bills, votes, members, committees (free API access, JSON/XML, bulk download). Needs a free key.
- ProPublica Congress API: member biographies and voting records (JSON). **Verify availability.**
- GovTrack.us data: voting records, bill text, amendments (JSON/CSV bulk).
- PolitiFact database: 1,000+ fact-checks with verdicts (True, Mostly True, Mixed, Mostly False, False), by scraping with permission or by partnership.
- Full Fact fact-checks (UK): a structural model for fact-checks, API with registration.
- Legislative text corpus: US federal bills and amendments, 2015–2024, from Congress.gov, GovTrack or academic archives.
- CRS classifications: topic and subtopic per bill, from Congress.gov or CRS.
- Synthetic claims: 500 in the brief, built as "Senator [real name] voted against [real bills] on [real topic]", with sub-claims, a ground-truth verdict from real votes, and Congress.gov links.
- Models: the brief names none. Suggested (verify): `bge-small-en-v1.5` or `e5-small`, `all-MiniLM-L6-v2`, `cross-encoder/ms-marco-MiniLM-L-6-v2`, a small NLI cross-encoder, an optional Ollama model.

## 7. Risks and mitigations

| Risk                                  | Mitigation                                                                                                      |
| ------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| False verdict presented as fact       | Deterministic verdict rules, human-review flag, confidence threshold, abstain or "unverifiable"                 |
| Missing vote read as "did not vote"   | Explicit gap analysis and fixed phrasing. "Never voted Yes" is blocked when records are missing                 |
| Missed relevant bill (recall failure) | Top-50 retrieval, hybrid search, query expansion, an official-category sweep and a recall metric on every build |
| Wrong entity (name collisions)        | Disambiguation with confirmation. Resolve ids before SQL                                                        |
| Wrong or disputed categorisation      | Official vs inferred label, structural-confidence penalty, correction and re-evaluation                         |
| Roll call is not the bill vote        | Map roll calls to vote type (passage, cloture, amendment). State which was counted                              |
| Decomposition misreads the claim      | Show the reading, ask for confirmation, test with an agreement metric                                           |
| LLM hallucination in the narrative    | Templated narrative, numeric check against SQL, NLI faithfulness, LLM never decides the verdict                 |
| Unsafe generated SQL                  | Read-only connection, table allow-list, parameterised verdict queries, executed SQL shown                       |
| Data licence and API changes          | Frozen snapshot, scripted download, check terms (PolitiFact needs permission), record the pull date             |
| Partisan bias                         | Neutral templates, per-party error report, same scope for both sides of a comparison                            |
| Small test sets overstate accuracy    | Report counts and confidence intervals, label the set as team-built, expand toward 100 claims                   |
| LLM too slow on CPU                   | Rule-based path as the default, optional LLM for decomposition only, a timeout and a fallback                   |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                                                                                                                        |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| MVP   | A CPU-only laptop demo decomposes a claim, disambiguates the senator, returns a graded verdict with a 100%-traceable evidence chain and explicit gaps, refuses to overreach, and shows a live scoreboard with ablations and a time-saved metric. |
| Full  | All five pillars on the 115th–118th Congresses, with bill recall ≥ 0.95, verdict agreement ≥ 0.90, false-negative rate < 1%, categorisation P ≥ 0.92 and R ≥ 0.88, 100% traceability, ablations and a documented failure analysis.               |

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

Use these specialist roles for Newsroom Verifier:

1. **PLAN_AGENT:** claim decomposition, entity/scope resolution, vote evidence analysis, verdict composition and editorial-review guardrail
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

## Queue-based production decision: Newsroom Verifier

### Queue assessment

**Recommended production choice:** RabbitMQ primary for bill/vote snapshot jobs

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
    Work[Newsroom Verifier workload] --> Q1{Continuous high-volume event stream?}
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
