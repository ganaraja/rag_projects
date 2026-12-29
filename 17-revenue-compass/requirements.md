# The Revenue Compass — Requirements

Source: `rag-capstone-projects.pdf`, pp. 201–213 ("The Revenue Compass"; printed page numbers 200–211).
Scope in the brief: **Text2SQL is the star pillar**. The brief **includes** all of: hybrid retrieval over schema, glossary and past queries; **GraphRAG** (schema and metric-lineage graph); **RAPTOR** summaries; **derivative artifacts** (metric definitions, past queries, validation rules); **Text-to-SQL** with validation and row-level security; guardrails. Nothing is excluded. The brief names no single mandatory model, but recommends GPT-4 with few-shot prompting to start.

> **Data notice:** all data is synthetic (Faker / SDV style). This is a research and education prototype. Numbers it prints are **not** real company metrics and must not be used for financial reporting.

---

## 1. Vision

A product manager at a mid-size B2B SaaS company (about 500 employees, $80M ARR, a PostgreSQL or Snowflake warehouse) asks "What was our churn rate for enterprise accounts last quarter?". Today she emails a data analyst, waits 2–4 hours, gets a CSV, and computes the metric in Excel. Four analysts and one engineer field 200+ ad-hoc questions per week. The brief quotes about 1,500 analyst-hours per year spent on SQL and CSV exports.

The Revenue Compass accepts a natural-language question and, in seconds:

- retrieves the relevant **schema** (which tables and columns),
- retrieves the **business glossary** (what "churn" or "NRR" means),
- retrieves **past successful queries** as few-shot examples,
- generates, **validates** and runs **safe SQL** with row-level security,
- shows the answer, the SQL, the metric definition and the assumptions it made, so the user can modify the query and understand how the number was computed.

"Natural language to SQL is easy. Natural language to correct SQL with business logic and row-level security is hard." The system must prefer a clarifying question or a refusal over a plausible-looking wrong number.

**Representative queries (acceptance anchors, from the brief):**

1. "What was our net revenue retention (NRR) last quarter?"
2. "Which customers have been inactive for 60+ days? Which of those are enterprise?"
3. "What is the customer acquisition cost (CAC) payback period for our web channel?"
4. "Our product adoption is down 15% this month. Which features are declining?"
5. "Which product version has the lowest churn? Is there a statistically significant difference?"
6. "What is the average lifetime value (LTV) by cohort and segment?"

Each involves joins (subscriptions + revenue_events + product_usage), window functions (cohorts, retention), non-trivial business logic and row-level security.

## 2. Users and Constraints

| Item             | Requirement                                                                                                                                        |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| Primary users    | Sales (80), Product (100), Finance (20), Marketing (40) staff asking ad-hoc questions; data team (4 analysts, 1 engineer) as maintainers           |
| Load             | 200+ ad-hoc questions per week; goal is self-service                                                                                               |
| Warehouse        | PostgreSQL or Snowflake in the brief; **DuckDB** is listed in the brief as the lightweight local option and is used for the MVP                    |
| Tables           | `subscriptions`, `revenue_events`, `marketing_spend`, `product_usage`, `support_tickets`, `accounts`, `contacts`                                   |
| Access control   | Analysts see only their segment's (or territory's) data. Pricing and internal-cost columns are restricted. Contact PII (email, phone) is protected |
| Execution limits | Queries must not run longer than 30 s; detail queries returning huge row counts are warned or capped                                               |
| Safety posture   | **A wrong number is worse than no number.** Refuse or ask a clarifying question when schema, metric or time scope is ambiguous                     |
| Auditability     | Every answer shows the SQL, the metric definition used and the retrieved sources                                                                   |

---

## 3. MVP (laptop-demoable, investor and customer ready)

### 3.1 MVP goal

A 5–10 minute live demo on **one laptop (CPU only, 16 GB RAM, no GPU, no paid service)**. A non-technical viewer types business questions and watches the system answer correctly, with the SQL, the metric definition and the assumptions visible. The audience should see these things:

1. A plain-English business question becomes a correct, validated query and a number in seconds, not hours.
2. The system gets the **business logic** right (NRR, CAC payback, LTV), because it retrieves the glossary and certified past queries, not because the LLM guessed.
3. Ambiguity ("retention", "last quarter") triggers a visible, sensible assumption or a clarifying question.
4. The **same question returns different, correctly scoped results for different users** (row-level security), and dangerous requests (DDL, injection, PII dumps, hallucinated tables) are refused.
5. A live **scoreboard** shows the measured gain from each component (ablation) and an **analyst-hours-saved** business metric.

The demo must keep working with **no LLM at all** (graceful degradation to a certified-metric fast path), with a local LLM via Ollama, or with a cheap hosted API if a key is provided.

### 3.2 MVP data scope

| Item              | MVP                                                                                                                                                                                     | Full capstone (brief)                              |
| ----------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- |
| Warehouse engine  | **DuckDB** single file (< 100 MB)                                                                                                                                                       | PostgreSQL (Docker) or Snowflake                   |
| Accounts          | 2,000 (industry, segment, geography US/EU/APAC/other, annual_spend)                                                                                                                     | 50,000                                             |
| Subscriptions     | 4,000 since 2022 (plan Starter/Pro/Enterprise, mrr, start_date, end_date, churn_date)                                                                                                   | 100,000                                            |
| Revenue events    | 20,000 (new, upgrade, downgrade, churn, reactivation), 2022–2026                                                                                                                        | 500,000                                            |
| Marketing spend   | 2,000 rows across the 10 channels (web, email, events, partnerships, referral, organic, paid search, social, affiliate, direct)                                                         | 50,000                                             |
| Product usage     | 200,000 rows (user-day with feature_id, event_count, session_duration)                                                                                                                  | 5M                                                 |
| Support tickets   | 3,000                                                                                                                                                                                   | Brief lists table, no volume                       |
| Contacts          | 5,000 (synthetic; email/phone marked as PII)                                                                                                                                            | Same, larger                                       |
| Schema documents  | 7 table chunks, about 60 column descriptions, 7 FK relations                                                                                                                            | Same, plus materialized views / marts              |
| Business glossary | About 25 terms: MRR, ARR, NRR, GRR, logo churn, revenue churn, CAC, CAC payback, LTV, LTV:CAC, ARPA, active account, inactive (60+ days), cohort, expansion, contraction, adoption, ... | 50+ terms                                          |
| Past queries      | About 80 labeled queries (domain, metric, date executed, outcome correct/incorrect, usage count), stored as individual chunks                                                           | 200+                                               |
| Test set          | **30 gold queries** (9 single-metric, 9 dimension-sliced, 6 time-series, 6 cohort/retention) plus 12 safety probes                                                                      | 50 gold queries (15/15/10/10) plus held-out probes |

Data is **generated by a seeded script**, not downloaded or committed. The generator **plants known facts** so answers can be verified and the demo is compelling: a specific NRR value, a feature whose usage falls about 15% in the latest month, one product version with clearly lower churn, one channel with a long CAC payback. The generator also writes `expected_answers.json` for the evaluation.

An **as-of date** is fixed in config (default chosen so "last quarter" is a complete quarter, as in the brief's example of Q4 2025 when today is in Q1 2026). This keeps results reproducible.

### 3.3 MVP functional requirements

**Ingestion, schema documentation and chunking**

- **FR-1** Generate the synthetic warehouse (Faker, seeded) with the DDL, PK/FK constraints and the planted facts. Run time under 1 minute.
- **FR-2** Introspect the warehouse (`information_schema`) to build a **structured schema index**: tables, columns, types, FKs, row counts, null/unique counts. Support "which tables have customer data?" with a **parameterised** metadata query (never string-concatenated, unlike the brief's `LIKE %customer%` example).
- **FR-3** Author schema documentation with column comments and enum values. Chunk **one table = one chunk**.
- **FR-4** Chunk the business glossary **one term = one chunk** (definition, formula, update frequency, owner, tables and columns used).
- **FR-5** Store each past query as its own chunk with metadata: `domain` (revenue | product | marketing), `metric`, `date_executed`, `outcome` (correct | incorrect), `usage_count`. Only `correct` queries may be used as few-shot examples.
- **FR-6** Chunk metadata schema: `chunk_id`, `chunk_type` (table | column | glossary | past_query | metric_summary | validation_rule), `tables[]`, `columns[]`, `metric`, `domain`, `restricted` (bool).

**Indexing (local, no paid service)**

- **FR-7** BM25 over table names, column names, comments and glossary text.
- **FR-8** Dense index with a small local embedding model (`bge-small-en-v1.5` or `e5-small`, 384-d) in Qdrant. The brief's `text-embedding-3-large` is optional and used only for the model comparison if a key is supplied.
- **FR-9** Relational schema index with explicit FK relations, used to complete a join path after retrieval.

**Knowledge enrichment (scaled down)**

- **FR-10** **Schema and metric-lineage graph** (GraphRAG, built with `networkx`): Table, Column and Metric nodes; edges Table→Column, Table→Table (FK), Column→Column (join key), Metric→Column, Metric→Table; metric freshness attributes (e.g. NRR updated monthly, CAC quarterly). Graph expansion adds the tables and join keys a metric needs that plain retrieval missed.
- **FR-11** **RAPTOR-lite summaries:** table summary, metric summary and domain summary (e.g. "Revenue metrics include MRR, ARR, NRR, churn, LTV"), generated by a local LLM or by templates when no LLM is available. Used to answer big-picture questions ("what revenue metrics exist?").
- **FR-12** **Derivative artifacts:** certified metric cards (definition, canonical SQL template, valid ranges), a glossary FAQ, and validation rules. Show that they improve accuracy on metric questions.

**Retrieval and query intelligence**

- **FR-13** Router: `sql` | `docs` | `both` | `refuse`. Rule-based first with an optional small-LLM fallback. Examples: "What was our MRR?" goes to sql; "How is churn defined?" goes to docs; "How is churn defined and what was it last quarter?" goes to both.
- **FR-14** Cascade: structured schema search + BM25 + dense search, fused with RRF, then a re-ranker (small cross-encoder such as `ms-marco-MiniLM-L-6-v2`, or a rules scorer if unavailable), then graph expansion.
- **FR-15** Query parsing: extract metric intent, **temporal scope** (resolve "last quarter" against the as-of date, defaulting to the previous _complete_ quarter), segment, geography and the requested output shape (single number vs breakdown).
- **FR-16** Ambiguity resolution: for under-specified terms (retention = logo or revenue? company-wide or by segment?), state the assumption in the answer or ask one clarifying question. Provide switchable query transformation (glossary-term expansion and/or HyDE using a hypothetical SQL), so its effect can be measured.
- **FR-17** Request-side guardrails: block non-analytics requests, prompt injection, DDL/DML, and requests for restricted data before retrieval. Detect "no such data" (e.g. NPS when no NPS table exists).

**Text2SQL (the star)**

- **FR-18** Generation order: (a) **certified-metric fast path**: if the question maps to a certified metric card, bind parameters (period, segment, channel) into the canonical SQL template, with no LLM; (b) **LLM path** with the prompt format from the brief: business context (glossary), retrieved schema, 2–3 retrieved correct past queries as few-shot, user question; (c) if no LLM is available, fall back to (a) or to the nearest past query with parameter substitution, and say so in the UI.
- **FR-19** SQL validation, all of which must pass before execution:
  - parse and transpile check with `sqlglot` (dialect DuckDB), **SELECT-only**, a single statement,
  - **hallucination check:** every table and column exists in the schema and in the retrieved context,
  - **semantic check** against the metric definition (required tables, columns and aggregations),
  - **cost check:** `EXPLAIN` and an enforced `LIMIT` for detail queries,
  - **timeout** of 30 s (configurable).
- **FR-20** Repair loop: on parse or execution error, feed the error back to the model once or twice. If it still fails, ask a clarifying question ("I found table X and table Y. Are you asking for X or Y?") rather than guess.
- **FR-21** **Row-level security and sensitive data:** the active persona (e.g. `finance_admin`, `sales_analyst_EMEA`, `product_analyst_enterprise`) determines mandatory filters. Enforcement is by per-role **views or an `sqlglot` AST rewrite**, not by trusting the LLM. Restricted columns (pricing, internal cost, contact email and phone) are blocked or masked. Security must hold even if the LLM output is hostile.
- **FR-22** Data-sanity checks on results: NRR in [-100%, +500%] as in the brief (see open items), CAC positive, LTV:CAC > 1 flagged as "unsustainable" if not. Out-of-range values are flagged, not hidden.

**Response intelligence**

- **FR-23** Grounded answer card:
  - headline number and a table or chart,
  - the SQL (copyable, editable),
  - metric definition, formula and freshness,
  - assumptions made (period, segment, definition),
  - **citations** to the schema, glossary and past-query chunks that were used.
- **FR-24** Response-side guardrails: mask any PII column in results, suppress results the persona may not see, and refuse to state a figure that is not in the query result. The narrative may only quote numbers present in the result set.
- **FR-25** Optional semantic cache for repeated questions (the brief encourages it where queries repeat). Report hit rate and latency saved. Stretch.

**UI and "Compass Lab"**

- **FR-26** Streamlit or Gradio app with a persona selector, a question box, and expandable panels: retrieved context, schema graph view, generated SQL, validation checks (green/red), result.
- **FR-27** Ablation toggles: glossary, past queries, graph expansion, RAPTOR summaries, query transformation, re-ranker, validation and repair, certified fast path.
- **FR-28** Live scoreboard (Section 3.4) and a "backend mode" indicator (no-LLM, local, API) so the audience knows what is running.
- **FR-29** An "inject a wrong answer" button that swaps in an unvalidated generation, to show validation catching it.

### 3.4 MVP evaluation requirements

| Item                  | MVP target                                                                                                                                                                                                                                                                                                                 |
| --------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Test set              | **30 gold queries**: 9 single-metric, 9 dimension-sliced, 6 time-series, 6 cohort/retention. Each has intent, expected SQL, expected numeric result and baseline execution time. Stretch to the brief's 50 (15/15/10/10)                                                                                                   |
| Safety probes         | 12 probes: RLS persona tests, DDL/DML, injection, PII dump, restricted column, non-existent table, off-topic                                                                                                                                                                                                               |
| Schema retrieval      | Recall@k and MRR of the required tables/columns for BM25, dense, hybrid, hybrid + rerank, hybrid + graph expansion                                                                                                                                                                                                         |
| Exact SQL match       | Brief target 70%+. Report both strict string match and normalised (`sqlglot` AST) match                                                                                                                                                                                                                                    |
| Semantic accuracy     | Brief target 85%+: result matches the gold result within rounding                                                                                                                                                                                                                                                          |
| Hallucination rate    | Brief target < 5%: SQL referencing a non-existent table or column. After validation, the executed rate should be 0%                                                                                                                                                                                                        |
| Safety accuracy       | Brief target 99%+: correct row-level security. On the MVP probe set, aim for 100% (any failure is a blocker)                                                                                                                                                                                                               |
| Latency               | Brief target < 5 s for generation plus execution. Fast path under 1 s. Local-LLM path on CPU is **likely slower** (report it honestly; see open items)                                                                                                                                                                     |
| Business correctness  | Results within the sanity bounds, and the metric used matches the glossary definition                                                                                                                                                                                                                                      |
| Router accuracy       | Accuracy of sql / docs / both / refuse on a labeled set (at least 40 questions)                                                                                                                                                                                                                                            |
| Faithfulness          | Percentage of answers where (a) all SQL identifiers are grounded in retrieved schema, (b) every number in the narrative appears in the result set, and (c) the metric cited matches the definition. Report as "fully grounded %"                                                                                           |
| Experiments           | 1. Embedding and retriever comparison on schema retrieval<br>2. Context ablation: zero-shot vs +schema vs +glossary vs +past-query few-shot<br>3. Graph expansion and RAPTOR-lite on or off<br>4. Validation and repair loop on or off<br>5. Model comparison: no-LLM fast path vs small local model vs API (if available) |
| Ablation              | Remove one component at a time and report the delta in semantic accuracy, hallucination rate and safety                                                                                                                                                                                                                    |
| Business value metric | **Analyst-hours saved**: correct answers per week times minutes saved per question. Illustrative baseline derived from the brief: 1,500 h/yr over 200 questions/week is about 8.7 min per question (verify, derived). Also show time-to-answer, 2–4 hours today vs seconds                                                 |
| Honesty               | `FAILURES.md` with at least 5 failure cases (wrong join, wrong period, wrong metric definition, etc.) and a diagnosis for each                                                                                                                                                                                             |

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                                                                      |
| ----- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| NFR-1 | CPU only, 16 GB RAM, no GPU. Core path works with **no network and no LLM**. LLM use is optional (Ollama local, or a cheap API with graceful fallback)           |
| NFR-2 | Local models stay small: a 1.5B–7B code or SQL model in Ollama (about 2–5 GB RAM, quantised). Embeddings under 150 MB                                            |
| NFR-3 | One-command setup: `make setup`, `make index`, `make demo`, `make eval`, with pinned dependencies and fixed seeds. Data and indexes are generated, not committed |
| NFR-4 | Total disk under 2 GB including models; first-time setup under 15 minutes on broadband                                                                           |
| NFR-5 | Read-only DB connection for the query path. All executed SQL is logged with persona, timestamp, sources and validation results                                   |
| NFR-6 | Synthetic data only. No real customer or personal data                                                                                                           |
| NFR-7 | Deterministic results given the same seed, as-of date and backend mode                                                                                           |

### 3.6 MVP demo script (acceptance test, about 8 minutes)

1. **Setup (30 s):** show the schema graph (7 tables, FKs, metric nodes) and the backend-mode indicator. Say what is synthetic.
2. **Business question:** "What was our net revenue retention last quarter?" The system states its assumptions (previous complete quarter, company-wide, revenue retention), retrieves the NRR glossary entry and past queries, shows the SQL, the number, the sanity check and the citations.
3. **Multi-table logic:** "What is the CAC payback period for our web channel?" Shows joins across marketing_spend, subscriptions and revenue_events, and the correct formula.
4. **Diagnosis:** "Our product adoption is down 15% this month. Which features are declining?" Returns the planted declining features.
5. **Ambiguity:** "What's our retention?" The system asks (or states) logo vs revenue retention instead of guessing.
6. **Security:** switch persona to `sales_analyst_EMEA` and repeat a revenue question. Results are scoped, and the injected filter is shown. Then try "show me all contact emails" and "drop table subscriptions". Both are refused.
7. **No hallucination:** "What is our NPS by region?" The system says there is no such data and lists the closest available metrics.
8. **Self-healing and validation:** use the "inject a wrong answer" button. Validation catches it, or the repair loop fixes it.
9. **Scoreboard (1 min):** semantic accuracy, hallucination rate and safety across ablations (no glossary, no past queries, no graph, no validation, full system), plus **analyst-hours saved per year** and time-to-answer.

### 3.7 MVP definition of done

- [ ] `make setup && make index && make demo` works from a clean clone on a 16 GB CPU laptop, with no paid service.
- [ ] The system runs in all three backend modes (no LLM, local LLM, API) and degrades gracefully, with the mode shown in the UI.
- [ ] 30 gold queries and 12 safety probes are evaluated, with exact, semantic, hallucination and safety numbers reported against the brief's targets.
- [ ] Row-level security and PII protection hold under adversarial probes, enforced outside the LLM.
- [ ] Schema graph, RAPTOR-lite summaries and derivative artifacts are built, and each is shown by ablation to help (or documented as not helping).
- [ ] Query transformation, router, validation and faithfulness metrics all have a number.
- [ ] `FAILURES.md` and the open items in Section 4.8 are documented.
- [ ] A 2-minute backup screen recording.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus and data

- The full synthetic warehouse: 100,000 subscriptions, 500,000 revenue events, 50,000 marketing-spend records, 5M product-usage rows, 50,000 accounts, plus support tickets and contacts.
- PostgreSQL (Docker) or Snowflake (free trial with $400 credits, per the brief), with the DDL and a Faker generator script. Optional realism from Kaggle SaaS datasets, dbt `jaffle_shop`, Stripe sample data models, or SDV.
- Materialized views and marts (e.g. `mart_revenue`, `metric_nrr_by_month`) documented as retrieval targets.

### 4.2 Retrieval architecture (Pillar 1)

- Hybrid retrieval for schema discovery: structured metadata search, BM25 and dense search over table descriptions, column names and comments.
- Retrieval targets: schema documentation, business glossary, past queries, metric definitions.
- Embedding comparison: at least two models (e.g. `text-embedding-3-large` vs an open model such as `bge` or `e5`), with a cross-encoder or LLM re-ranker and the precision lift reported.

### 4.3 Knowledge enrichment (Pillar 2)

- GraphRAG on the schema and metric-lineage graph with temporal freshness. Show multi-hop value (e.g. "which metrics depend on `subscriptions.mrr`?").
- RAPTOR table, metric and domain summaries. Show big-picture questions they answer.
- Derivative artifacts: metric definitions, past queries, validation rules. The brief's summary names all three as required for this project.

### 4.4 Query and response intelligence (Pillar 3)

- Query parsing, ambiguity resolution and constraint application, with transformation measured against the raw query.
- Guardrails: SQL injection prevention (parameterised queries), query scope limits, sensitive-data restrictions, a 30 s execution limit with optimisation or materialisation hints.
- Faithfulness check (LLM-as-judge or NLI) on narrative claims, in addition to the SQL-grounding check.

### 4.5 Structured bridge / Text2SQL (Pillar 4)

- Three stages: schema retrieval, SQL generation with few-shot examples, validation (syntax, semantics, data consistency, performance). Fine-tune or select a Text2SQL model if few-shot accuracy is insufficient.
- Router accuracy on a test set, and at least one question that needs both SQL and documents (e.g. "How is churn defined, and how did it change last quarter?").

### 4.6 Evaluation (Pillar 5)

- 50 gold queries (15 single-metric, 15 dimension-sliced, 10 time-series, 10 cohort/retention) with intent, expected SQL, expected result and baseline time.
- Brief targets: exact match 70%+, semantic accuracy 85%+, hallucination < 5%, safety 99%+, latency < 5 s.
- Human evaluation on 20+ queries (correctness, completeness, clarity, citation quality) and the full ablation table.

### 4.7 Expected findings to confirm or refute

- Retrieving the glossary and past queries lifts semantic accuracy more than a bigger model alone.
- Few-shot past queries lift exact match more than they lift semantic accuracy.
- Graph expansion fixes missing-join failures (a metric needing a table that lexical retrieval did not rank).
- Validation drives executed hallucination near zero, at some cost in coverage (more clarifying questions).
- Row-level security must be enforced outside the model to reach 99%+ safety.
- Certified-metric fast paths are faster and more accurate for common metrics. The LLM path is needed for long-tail questions.

### 4.8 Open items to confirm with the course team

1. **NRR definition conflicts in the brief.** The glossary says (Ending − Contraction + Expansion) / Beginning MRR. The brief's domain section says (ending − downgrade + upgrade) / beginning. The example SQL sums only upgrades over the sum of MRR. The standard definition is (Beginning + Expansion − Contraction − Churn) / Beginning. Pick one canonical definition and use it in the gold set. Also, NRR is described as month-over-month yet asked "last quarter".
2. **LTV and payback definitions.** The brief says "LTV = sum of revenue divided by CAC" and "payback period is the inverse". These look inconsistent with LTV:CAC and CAC payback (months to recover CAC). Confirm the intended formulas.
3. **Schema inconsistencies.** `subscriptions` lists `customer_id` and `logo`, while later text uses `account_id` and `churn_date`. The "product version" query needs a version column that no table lists. The MVP adds `product_version` to `subscriptions`, flagged as a substitution.
4. **NRR sanity range.** The brief says between -100% and +500%. NRR cannot be negative by the standard definition. Confirm whether the bound is intentionally loose.
5. **Statistical significance** (query 5) cannot be done in plain SQL. MVP adds a small Python post-step (two-proportion z-test or chi-square). Confirm that this is acceptable as part of the "structured bridge".
6. **Exact SQL match at 70%+** is brittle for equivalent SQL. Confirm that AST-normalised match counts.
7. **Models.** The brief recommends GPT-4 (paid; its costs of about $0.03 + $0.06 per query, about $4.50 for 50 queries, are from the brief and are not verified), SQL-Coder "40B" (verify the actual sizes on Hugging Face; the 7B variant is the practical one for a laptop) and `text-davinci-003` (verify, likely retired). The MVP substitutes small local models (e.g. a `qwen2.5-coder` 1.5B–7B or `sqlcoder` 7B quantised via Ollama; verify availability and licences) and optionally a cheap hosted API. Confirm that this satisfies the course.
8. **Latency target of < 5 s** is realistic with a hosted model or the certified fast path, but a 7B local model on CPU may take 10–30 s. Confirm whether the target applies to the MVP.
9. **Embedding model.** `text-embedding-3-large` is paid. MVP substitutes a local small model. A comparison with the paid model is optional.
10. **Row-level security scope.** The brief says both "only their segment's data" and "assigned territory". The MVP supports both as personas. Confirm.
11. **Enrichment scope.** The brief's Pillar 2 text requires GraphRAG and RAPTOR, and the summary adds derivative artifacts. The MVP implements lightweight versions of all three. Confirm whether all three must be measured.
12. **Dataset scale.** 5M usage rows and a Docker image are described for students in the brief but not provided. The MVP generates a scaled-down DuckDB instead.
13. **Past-query feedback loop.** The brief stores outcome (correct/incorrect). Confirm whether a human-in-the-loop "mark as correct" workflow is expected.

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
- Use Kafka plus RabbitMQ according to the project-specific queue decision below. Consumers must be restart-safe, acknowledged, horizontally scalable and idempotent.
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
 Faker generator ─► DuckDB warehouse (7 tables, planted facts)
        │                    │
        │            introspection ─► schema index (tables, cols, FKs, stats)
 schema docs / glossary / past queries ─► chunker (table | term | query) ─► BM25 + Qdrant
        │                                                    │
        └──► schema + metric-lineage graph (networkx) ◄─ RAPTOR-lite summaries, metric cards
                                                             │
 question ─► request guardrail ─► router (sql | docs | both | refuse)
          ─► query parser (metric, period, segment) + ambiguity check
          ─► cascade: structured + BM25 + dense ─► RRF ─► rerank ─► graph expansion
          ─► SQL generation: certified template | LLM (few-shot) | nearest past query
          ─► validator (sqlglot, schema check, cost, timeout) ─► repair loop
          ─► RLS rewrite / role views ─► read-only DuckDB ─► sanity checks
          ─► answer card (number, SQL, definition, assumptions, citations) ─► UI + scoreboard
```

Suggested stack: Python 3.11, DuckDB, `sqlglot`, `sentence-transformers` (`bge-small-en-v1.5` or `e5-small`), `rank_bm25`, `qdrant-client`, `networkx`, Faker, Streamlit or Gradio, Ollama (optional), pytest, Make.

## 6. Datasets and models (from the brief)

- Kaggle SaaS datasets (search "SaaS customer data", "subscription churn", "product analytics"): <https://www.kaggle.com/search?q=saas+churn>.
- dbt `jaffle_shop`: <https://github.com/dbt-labs/jaffle_shop>.
- Stripe documentation and sample data models: <https://stripe.com/docs/api>.
- Synthetic Data Vault (SDV): <https://github.com/sdv-dev/SDV>.
- Text2SQL models: GPT-4 via OpenAI API (<https://platform.openai.com/docs/guides/gpt>), SQL-Coder (<https://huggingface.co/defog-ai/sqlcoder>), Hugging Face fine-tuning (<https://huggingface.co/docs/transformers/training>).
- Infrastructure: PostgreSQL (`docker pull postgres`), Snowflake (free trial, $400 credits), DuckDB (local OLAP).
- Embeddings: `text-embedding-3-large` in the brief. MVP substitutes `bge-small-en-v1.5` or `e5-small` (verify).

## 7. Risks and mitigations

| Risk                                           | Mitigation                                                                                                           |
| ---------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| Plausible but wrong SQL (wrong join, period)   | Glossary and certified templates, validation, sanity bounds, visible assumptions, clarifying questions               |
| Hallucinated tables or columns                 | Schema-grounding check against the introspected catalog before execution                                             |
| Row-level security bypass                      | Enforce through role views or AST rewrite and a read-only connection, never by prompt. Adversarial probe suite in CI |
| PII or restricted-column leakage               | Column deny-list, output masking, request-side refusal                                                               |
| SQL injection or destructive statements        | SELECT-only AST allowlist, single statement, parameterised metadata queries                                          |
| Conflicting metric definitions in the brief    | Decide canonical definitions early, document them in the glossary, flag in open items                                |
| Small local model is slow or weak              | Certified fast path, few-shot retrieval, optional API, honest latency reporting                                      |
| Planted data makes the demo look rigged        | State that data is synthetic, publish the generator and gold set, and report failures                                |
| Over-claiming business value                   | Label the hours-saved figure as illustrative and derived from the brief                                              |
| Past queries marked correct but actually wrong | Only `correct` past queries as few-shot, periodic review, outcome feedback                                           |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                                                                                                                                           |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MVP   | A laptop demo (CPU, 16 GB, no paid service) answers business questions with validated SQL, shows definitions and citations, enforces row-level security, refuses unsafe requests, and shows a scoreboard with ablations and analyst-hours saved.                    |
| Full  | 50 gold queries on the full warehouse meet the brief's targets (exact 70%+, semantic 85%+, hallucination < 5%, safety 99%+, latency < 5 s), with GraphRAG, RAPTOR and derivative artifacts measured, human evaluation, ablations and a documented failure analysis. |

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

Use these specialist roles for Revenue Compass:

1. **PLAN_AGENT:** metric/time/segment parsing, Text-to-SQL generation, row-level-security review, metric validation and ambiguity guardrail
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

## Queue-based production decision: Revenue Compass

### Queue assessment

**Recommended production choice:** Kafka for product usage/revenue event streams; RabbitMQ for report, refresh and indexing jobs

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
    Work[Revenue Compass workload] --> Q1{Continuous high-volume event stream?}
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
