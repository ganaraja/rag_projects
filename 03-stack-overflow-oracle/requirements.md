# The Stack Overflow Oracle — Requirements

Source: `rag-capstone-projects.pdf`, printed pp. 44–55 ("The Stack Overflow Oracle").
Scope in the brief: **retrieval fundamentals at massive scale: dense vs. sparse, efficiency engineering, version and recency signals, code-aware chunking**. The brief closes with "No GraphRAG. No Text2SQL. No derivative artifacts. Pure retrieval." It does **not** exclude metadata enrichment (recency, votes, acceptance, closed/duplicate status, code-snippet extraction), and it does describe a **structured metadata layer** (Posts, Comments, Tags, Votes) that can be filtered with SQL. The five-pillar rule (pp. 5–8) still expects an enrichment technique, a structured bridge and a router. Where the brief and that rule conflict, this document picks a **lightweight option** and flags it as an open item (section 4.8).

> **Licence notice:** Stack Overflow content is CC BY-SA 4.0. Every displayed answer must show attribution (author, link to the original post, licence). Do not commit the data dump or derived index files to the repository.

---

## 1. Vision

A developer hits `TypeError: cannot read property 'map' of undefined`. She has seen it before, searches Stack Overflow, and gets 10,000 results. The first 50 are from 2015 and describe a pattern that is now an anti-pattern. The modern answer sits at position 87. The Oracle must return **the answer that matches her language, framework version and error context in position 1**, in under 200 ms so that it can sit inside an IDE.

The corpus is large (23M+ questions, 35M+ answers, 60M+ comments), so efficiency matters. The contrast between methods is stark:

- error messages and code patterns are keyword-exact (**BM25 wins**),
- conceptual questions need semantic matching (**embeddings win**),
- version-specific answers look alike in embedding space, but one is current and one is obsolete (**re-ranking and recency signals are essential**).

**Representative queries (acceptance anchors, from the brief):**

1. "TypeError: cannot read property 'map' of undefined in JavaScript" (error-specific, exact match likely)
2. "How do I handle race conditions in async/await?" (conceptual, language-specific)
3. "What is the difference between == and === in JavaScript?" (canonical Q&A, stable answer)
4. "Why is my Python list comprehension slow?" (diagnostic, depends on data size and pattern)
5. "How do I deploy a Docker container to AWS ECS?" (process-oriented, steps and tools)
6. "C++ template metaprogramming: how do I specialize on enable_if?" (advanced, few good answers)

## 2. Users and Constraints

| Item             | Requirement                                                                                                                                                           |
| ---------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Primary user     | A professional developer inside an IDE, a search box or an assistant tool (JetBrains, VS Code, Copilot-style tools)                                                   |
| Market           | Developer-tools company; global audience of 20M+ developers                                                                                                           |
| Corpus (full)    | Stack Overflow only: 23M+ questions, 35M+ answers, 60M+ comments; ~170 GB compressed dump (the brief is inconsistent about compressed vs. uncompressed sizes: verify) |
| Long tail        | ~15% of questions have 1 answer, ~60% have 1–5 answers, some have 20+. The accepted answer is usually best, but not always                                            |
| Version decay    | A 2015 answer can be obsolete or an anti-pattern today (e.g. React class components vs. hooks, Python 2 vs. 3)                                                        |
| Duplicates       | ~15% of questions are near-duplicates; new questions should map to older answered ones (or their master question)                                                     |
| Intent variance  | "How do I async in JavaScript?" can mean callbacks, promises, async/await or rxjs depending on context                                                                |
| Latency          | **< 200 ms** end to end for IDE integration                                                                                                                           |
| Safety and trust | Never invent code. Every snippet comes from a retrieved post, with attribution. Pasted secrets must not leak into logs or prompts                                     |

---

## 3. MVP (laptop-demoable, customer and investor ready)

### 3.1 MVP goal

A 5–10 minute live demo on **one laptop: CPU only, 16 GB RAM, no GPU, no paid service required**. An optional local LLM (Ollama) or a cheap API can add a synthesised answer; without it, the system degrades gracefully to extractive answer cards. The audience should see these things:

1. **The right answer lands in position 1, not position 87.** A live scoreboard compares raw keyword search (the "Stack Overflow search" baseline) with the Oracle: median rank of the correct answer, MAP@10, NDCG@10.
2. **Different queries get different retrieval methods.** An exact error string is served by BM25, a conceptual question by embeddings, and the router shows why.
3. **Obsolete answers are demoted, canonical ones are kept.** A Python 2 vs. 3 question surfaces the Python 3 answer without burying timeless answers.
4. **Code first.** "How do I reverse a Python list?" returns the code snippet, then the explanation.
5. **Trust.** Every answer carries attribution and a citation. Off-topic or injection attempts are refused, and secrets pasted in an error trace are redacted.
6. **It scales, and you can see the numbers.** A cost calculator extrapolates storage and latency from the laptop subset to the 23M corpus.

**Business angle / value metric:** the "scrolling tax". The dashboard reports the **expected rank of the first correct answer** and converts it to developer time using a stated, editable assumption (e.g. ~15 s of scanning per result; label as an assumption). Moving the correct answer from rank ~N to rank 1, multiplied by searches per developer per day and developer count, gives an illustrative hours-saved figure. The same stack applies to a company's internal Q&A or wiki, which is the sales hook for enterprise customers.

### 3.2 MVP data scope

| Item             | MVP (laptop)                                                                                                                                                                                                                                                               | Full capstone                                                 |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| Source           | Stack Exchange Data Dump, Stack Overflow only, streamed and sampled (no full extraction): <https://archive.org/details/stackexchange>. Alternatives if the full dump is impractical: a team-hosted pre-sampled file downloaded by script (verify availability and licence) | Full dump, 2011 onward                                        |
| Questions        | **~20,000** questions with score > 0, at least one answer, 2011 onward, stratified by language and by year bucket                                                                                                                                                          | ~10M questions, ~20M answers (the brief's recommended subset) |
| Languages / tags | Python, JavaScript, Java, C#, C++, Go, Rust, plus tag clusters needed by the representative queries (react, docker, amazon-ecs, templates)                                                                                                                                 | All major languages and frameworks                            |
| Answers          | All answers of the sampled questions (expected ~35K)                                                                                                                                                                                                                       | ~20M                                                          |
| Canonical set    | Force-include ~10–30 questions with > 100K views (for the canonical-answer metric)                                                                                                                                                                                         | All                                                           |
| Duplicates       | Duplicate links for sampled questions, with masters force-included (the link table name and format in the dump need verification)                                                                                                                                          | All                                                           |
| Comments         | Optional: only comments with score >= 2 or flagged caveats; may be skipped in the MVP                                                                                                                                                                                      | All 60M+                                                      |
| Chunks           | ~20K Q+A chunks, ~15–25K answer/code chunks (expected total 40–60K; report actual)                                                                                                                                                                                         | Tens of millions                                              |
| Snapshot date    | Fixed `REFERENCE_DATE` (the dump date) used for all `age_days` values, so results are reproducible                                                                                                                                                                         | Same                                                          |
| Test set         | **30 queries as in the brief** (10 error, 10 conceptual, 5 version-specific, 5 framework-specific), plus 20 more held-out queries to reach 50 (stretch)                                                                                                                    | 50+ held-out queries                                          |

Data is downloaded and sampled by script and is not committed. Record the dump date and the sampling seed.

### 3.3 MVP functional requirements

**Ingestion, structuring and chunking**

- **FR-1** Stream-parse `Posts.xml` (and optionally `Comments.xml`, `Tags.xml`) from the dump without extracting it fully. Keep the schema from the brief: Posts (`post_id`, `post_type`, `title`, `body`, `owner_user_id`, `creation_date`, `score`, `favorite_count`, `view_count`, `accepted_answer_id`, `tags`, `closed_date`) and Comments (`comment_id`, `post_id`, `user_id`, `text`, `creation_date`, `score`).
- **FR-2** Stratified sampling by language and year bucket with a fixed seed. Report the realised distribution. Drop questions with score <= 0 and flag closed ones.
- **FR-3** Load posts and metadata into PostgreSQL (the structured layer): `posts`, `tags`, `chunks`, `dup_links`. Add indexes for filtering on language, date, score and views.
- **FR-4** Extract code blocks (`<pre><code>`) separately from prose. Strip HTML but keep code verbatim, including whitespace.
- **FR-5** Chunking, three strategies selectable by config (needed for Experiment 5):
  - **Coarse:** title + body + accepted (or top-scored) answer = one chunk (500–2000 tokens).
  - **Fine-grained:** title, body, each answer, each code snippet as separate chunks.
  - **Hybrid (default):** question + accepted answer as one chunk, plus code snippets as separate, boosted chunks. Answers over 1500 tokens are split into reasoning / code / explanation / caveats.
- **FR-6** Chunk metadata follows the brief's schema: `chunk_id`, `question_id`, `question_title`, `question_tags[]`, `answer_id`, `answer_score`, `accepted_answer`, `question_view_count`, `age_days`, `chunk_type` (`question_with_answer` | `answer` | `code`), `language`, `frameworks[]`, `keywords[]`. Add `closed`, `duplicate_of`, `author`, `url`, and `license`.

**Indexing**

- **FR-7** Sparse index: PostgreSQL full-text search (BM25) or `rank_bm25`/Tantivy. The tokenizer must keep identifiers and error strings intact (`TypeError`, `Array.prototype.map`, `enable_if`). Run the BM25 baseline on the raw text so the contrast with dense retrieval is meaningful.
- **FR-8** Dense index: Qdrant (flat or HNSW) with at least **two local embedding models** (Pillar 1 comparison):
  - `sentence-transformers/all-MiniLM-L12-v2` (from the brief; 384-d; no native Matryoshka support, so truncated dimensions serve as a control).
  - A Matryoshka-trained local model, e.g. `nomic-embed-text-v1.5` (768-d, truncatable; **substitution for the brief's OpenAI `text-embedding-3-large`, which needs a paid key**; verify model card, prefixes and licence).
  - Optional (not required): OpenAI `text-embedding-3-small/large` if a key is available, to reproduce the brief's setup.
- **FR-9** Dimension sweep for Experiment 1: the brief's 256/512/1024/1536 are replaced by the dimensions the local model supports (e.g. 64/128/256/512/768). Say so explicitly in the report.
- **FR-10** Embedding cost control: embed with batching, cache to disk, and make `make index` resumable. A `SMOKE=1` mode uses ~3K questions for a 2-minute build.

**Retrieval pipeline (cascade)**

- **FR-11** Query router (cheap and rule-based first, optional small LLM): classifies a query as `error` (contains an exception name, stack-trace fragment, quoted message), `conceptual`, `version-specific` (mentions a version, "py2/py3", ES6, hooks, "before/after"), `howto-code`, `structured` (asks about votes, dates, counts, "top", "most upvoted", "since"), or `mixed`. Report routing accuracy on a labelled set.
- **FR-12** Hybrid retrieval: BM25 top-20 and dense top-20, fused with RRF. The router can change the weights (BM25-heavy for errors, dense-heavy for conceptual).
- **FR-13** Metadata scoring layered over the fused score:
  - **Recency boost** exactly as in the brief: `age_days < 730` x 1.5; `age_days > 1825` x 0.5 unless `view_count > 10000` and accepted, in which case x 1.0 (canonical answers preserved).
  - Quality signals: score, accepted flag and view count as a bounded prior.
  - Closed or off-topic questions are demoted. Duplicates are redirected to the master question's answers.
- **FR-14** Cross-encoder re-ranking of the top-20 with `cross-encoder/ms-marco-MiniLM-L-12-v2` (from the brief). A smaller L-6 variant is allowed as a latency fallback (substitution, state it). Zero-shot in the MVP; fine-tuning on voting behaviour (the brief's idea) is a full-capstone item.
- **FR-15** Version-match scorer: extract version intent from the query (Python 2 vs. 3, ES5/ES6/async-await, class vs. hooks) and version evidence from tags, text and `age_days`. Combine with the cross-encoder score. Used for Experiment 4.
- **FR-16** Latency budget per stage is logged (p50 / p95). Target < 200 ms end to end on the subset, including the re-ranker. If the re-ranker blows the budget, expose a "fast mode" that skips it and report both.

**Query and response intelligence**

- **FR-17** Request-side guardrails (before the retriever): reject non-programming queries ("what is the weather"), prompt injection ("ignore previous instructions"), and requests for malicious code (e.g. malware). **Redact secrets and PII** (API keys, tokens, emails, IPs, file-system paths with usernames) from pasted error traces before they are logged or sent to any LLM.
- **FR-18** Query transformation, at least one, switchable for measurement:
  - **Error-message normalisation:** strip file paths, line numbers, variable names and quoted identifiers; keep the exception type and message template.
  - **Intent/version extraction** feeding FR-11 and FR-15.
  - **HyDE or query rewriting** when a local LLM is available (optional).
- **FR-19** Answer card (default, no LLM): the top result shown as the code snippet first, then the explanation, with the other candidate answers listed below. Each card shows score, accepted flag, post date, a "may be outdated" badge when old and non-canonical, tags, and attribution (author, link, CC BY-SA 4.0).
- **FR-20** Optional synthesis (Ollama or a cheap API): the brief mentions "creates a synthesis from multiple answers". If an LLM is available, generate a short synthesis **from the top-k retrieved chunks only**, with inline citations `[1]`, `[2]`. Without an LLM, the app shows the extractive card and says so. No feature may require the LLM.
- **FR-21** Response-side guardrails and grounding:
  - Every code block shown must be a **verbatim substring** of a retrieved chunk (extractive guarantee). In synthesis mode, any code that is not found in the evidence is suppressed or flagged.
  - Every claim sentence needs at least one citation. Sentences without support are removed or marked "unverified".
  - No secrets or PII in the output. A licence/attribution footer is always present.
  - **Abstain** ("No confident answer found in the indexed corpus") when the top fused or re-ranked score is below a calibrated threshold. This keeps coverage honest.
- **FR-22** Duplicate detection: if the query is a near-duplicate of a known question (embedding similarity above a threshold plus title overlap), show "This looks like a duplicate of ..." and redirect to the master question's best answer.

**Structured bridge**

- **FR-23** The PostgreSQL metadata store answers structured questions such as "most upvoted Python answers about pandas merge since 2022", "how many questions are tagged `fastapi`", "newest accepted answer about React hooks". Implement a **template-based NL-to-SQL translator** (slot filling: language/tag, date range, sort key, limit) that produces parameterised, read-only SQL on a fixed schema. No free-form SQL generation. Show the generated SQL in the UI.
- **FR-24** At least one demo query needs **both** paths: SQL filters candidates (language, date, minimum score) and hybrid retrieval ranks them.

**Retrieval Laboratory and UI**

- **FR-25** Streamlit or Gradio app with search box, router decision, side-by-side retrieval modes (BM25, dense, hybrid, hybrid + recency, hybrid + recency + re-rank), per-stage latency, and a "show evidence" view with the score breakdown per result.
- **FR-26** Toggles for each component (router, query transformation, recency, re-ranker, code chunks, guardrails) so ablations can be shown live.
- **FR-27** Scoreboard and cost-calculator pages (see 3.4 and 3.6).

### 3.4 MVP evaluation requirements

| Item              | MVP target                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Test set          | **30 queries from the brief**: 10 error-specific, 10 conceptual, 5 version-specific, 5 framework-specific. Stretch to 50 held-out queries (satisfies the cross-pillar rule). Queries must resolve to posts present in the MVP subset; report what fraction of the queries have at least one relevant answer in the subset                                                                                                                                                                                                                                                                                                       |
| Labels            | The brief's vote-based labels, per answer: accepted = 3; score > 50 = 2; score 1–50 = 1; score < 0 or closed = 0. Duplicates map to the master question. Chunks are scored through their `answer_id`. Add a manual spot-check of ~10 queries (labels from votes are noisy, especially for version questions). Say that this is a limitation                                                                                                                                                                                                                                                                                     |
| Retrieval metrics | MAP@10, MAP@20, NDCG@10, Recall@100, MRR and P@1                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| Latency           | p50 / p95 per stage and end to end vs. the 200 ms target. For Experiment 1, the brief's "256-dim < 50 ms vs. 1536-dim > 200 ms" test is replaced by the local dimensions; report the extrapolation to 23M                                                                                                                                                                                                                                                                                                                                                                                                                       |
| Coverage          | Fraction of the 30 queries that return any answer (brief goal: > 98; the percent sign is missing in the PDF text, so confirm). With abstention enabled, report coverage and abstention rate separately                                                                                                                                                                                                                                                                                                                                                                                                                          |
| Bonus metrics     | Duplicate-detection hit rate (yes/no per known duplicate pair); canonical-answer surfacing: for the force-included >100K-view questions, is the accepted/top answer at rank 1                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| Router            | Routing accuracy on a labelled query set (target >= 90% on the 30–50 test queries)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| Experiments       | The five from the brief, scaled to the MVP corpus:<br>1. Matryoshka dimensions: embedding time, vector storage, index build time, per-query latency, MAP@10, Pareto frontier, extrapolation to 23M<br>2. BM25 vs. dense on error vs. conceptual queries (MAP@10 per group; brief's illustrative values: BM25 0.80 / 0.45, dense 0.50 / 0.75)<br>3. Hybrid with and without recency boosting<br>4. Cross-encoder re-ranking for version specificity (version-match P@3; modern-answer boost for 2020+ questions)<br>5. Coarse vs. fine-grained vs. hybrid chunking (MAP@10, code snippet in top-5, chunk size mean and variance) |
| Ablation          | Disable one component at a time (query transformation, router, recency, re-ranker, code chunks, guardrails/abstention) and report the quality delta                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| Faithfulness      | Percentage of displayed code blocks that are verbatim from the evidence (target 100% by construction). In synthesis mode: percentage of claim sentences supported by a cited chunk, scored by a small NLI model or an LLM judge if available, otherwise lexical-overlap plus code-match (state which was used). Citation validity rate                                                                                                                                                                                                                                                                                          |
| Human evaluation  | 20 queries rated on correctness, completeness, clarity, citation quality (1–5), by the team; state that no external reviewers were used if that is the case                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| Honesty           | `FAILURES.md` with at least 5 failure cases (e.g. the C++ `enable_if` long-tail query, a subset-coverage miss, an outdated-but-voted answer), each with a diagnosis                                                                                                                                                                                                                                                                                                                                                                                                                                                             |

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                                                                                                                                     |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| NFR-1 | Runs on one laptop: CPU only, 16 GB RAM, no GPU, no paid service. Index and query-time RAM reported; target < 4 GB at query time                                                                                                |
| NFR-2 | Works fully offline after setup (models and data cached). The LLM is optional and local (Ollama) or a cheap API, with graceful degradation to extractive cards                                                                  |
| NFR-3 | One-command flow: `make setup` (env, pinned deps, model download), `make index` (download, sample, chunk, embed; resumable; `SMOKE=1` for a fast path), `make demo` (UI), `make eval` (all metrics, tables, charts, scoreboard) |
| NFR-4 | Reproducible: pinned dependencies, fixed seeds, fixed `REFERENCE_DATE`, recorded dump date, results written to `results/` as CSV and PNG                                                                                        |
| NFR-5 | Index build for the full MVP subset finishes in under ~60 minutes on a laptop (estimate: verify and report the real figure); `SMOKE=1` finishes in under ~5 minutes                                                             |
| NFR-6 | End-to-end query p95 < 200 ms with the re-ranker on the MVP subset, or a documented fast mode that meets it                                                                                                                     |
| NFR-7 | Licence compliance: attribution on every shown answer, no redistribution of the dump or index. No PII or secrets are persisted; session logs are redacted                                                                       |
| NFR-8 | Pre-built index artifact option (downloaded by script) so a live demo does not depend on a long build                                                                                                                           |

### 3.6 MVP demo script (5–10 minutes)

| Min  | Step                                                                                                                                                                                                                                                  |
| ---- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0:00 | **Pitch (30 s):** "The right answer is at position 87. We put it at position 1 in under 200 ms, on this laptop." Show the corpus size, index size, and the baseline-vs-Oracle scoreboard (median rank of the correct answer, MAP@10, p95 latency)     |
| 0:30 | **Error query (query 1):** "TypeError: cannot read property 'map' of undefined in JavaScript". The router picks BM25-heavy; show that dense-only misses the exact message while BM25 and hybrid hit it                                                |
| 1:30 | **Conceptual query (query 2):** "How do I handle race conditions in async/await?" Dense and hybrid beat BM25; the evidence view shows different vocabulary ("promise", "mutex", "await") matching the same concept                                    |
| 2:30 | **Version and recency:** "How do I iterate over a dictionary?" with the Python 2 vs. 3 case. Toggle recency and the re-ranker on and off: the Python 3 answer enters the top 3, while a canonical 100K-view answer is not demoted                     |
| 4:00 | **Code first:** "How do I reverse a list in Python?" The snippet is shown first, then the explanation, with attribution                                                                                                                               |
| 4:45 | **Duplicate and canonical:** paste a reworded question; the system redirects to the master question. Show `==` vs. `===` (query 3) surfacing the canonical answer at rank 1                                                                           |
| 5:30 | **Structured + unstructured:** "most upvoted Python answers about pandas merge since 2022". Show the generated SQL filter and the ranked results                                                                                                      |
| 6:30 | **Guardrails:** an off-topic query and a prompt-injection attempt are refused. A pasted trace with an API key is redacted. An obscure query (C++ `enable_if`, query 6) either returns a cited result or abstains honestly                             |
| 7:30 | **Scoreboard and ablation:** MAP@10 / NDCG@10 / P@1 / median rank for BM25, dense, hybrid, + recency, + re-rank; then the ablation table, then latency per stage                                                                                      |
| 8:30 | **Scale and business:** the cost calculator extrapolates storage and latency to 23M questions at each embedding dimension and shows the "scrolling tax" hours-saved estimate with its assumptions. Close with the enterprise-Q&A and IDE-plugin angle |

A 2-minute backup screen recording is part of the deliverable.

### 3.7 MVP definition of done

- [ ] `make setup && make index && make demo && make eval` works from a clean clone on a CPU-only 16 GB laptop (`SMOKE=1` path included).
- [ ] The subset has ~20K questions with a documented sampling procedure, dump date and `REFERENCE_DATE`.
- [ ] Router, hybrid + RRF, recency boost, cross-encoder re-rank, version scorer and code-aware chunking are all demoed and individually toggleable.
- [ ] Two embedding models compared, with a dimension sweep and a Pareto chart.
- [ ] All 5 experiments have a table, a chart and a conclusion. An ablation table is included.
- [ ] Guardrails on both sides, with code-verbatim grounding, attribution and abstention. The faithfulness number is reported.
- [ ] Structured query path (template-based) demoed, including one query that needs both paths. Routing accuracy is reported.
- [ ] `FAILURES.md` with at least 5 diagnosed failures. Label noise and subset-coverage limitations are documented.
- [ ] Scoreboard, cost calculator and value-metric pages are in the UI. A 2-minute backup recording exists.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus

- Stack Overflow from 2011 onward, score > 0: ~10M questions and ~20M answers (the brief's recommendation). Comments, tags, votes, and duplicate links. Use Stack Overflow only (the brief excludes other Stack Exchange sites).

### 4.2 Retrieval architecture (Pillar 1)

- Code-aware chunking at three granularities, with measured evidence (Experiment 5).
- At least two embedding models compared (e.g. `all-MiniLM-L12-v2` or `paraphrase-multilingual-MiniLM-L12-v2` vs. OpenAI `text-embedding-3-large`/`small`), plus a Matryoshka sweep at 256/512/1024/1536 on a 500,000 Q&A stratified subset, extrapolated to 23M.
- Hybrid BM25 + dense (RRF) + cross-encoder; the brief suggests training or fine-tuning the cross-encoder on voting behaviour.
- Vector store options from the brief: Weaviate (self-hosted), Pinecone (paid beyond 1M vectors), Elasticsearch + BM25, PostgreSQL + Qdrant (good for SQL + semantic hybrid queries).

### 4.3 Knowledge enrichment (Pillar 2)

- The brief's enrichment is **metadata-driven**: recency, votes, acceptance, closed status, language/tags, code-snippet extraction, duplicate linking.
- The brief says "no derivative artifacts"; the five-pillar rule expects one of RAPTOR, GraphRAG or derivative artifacts. **Open item to confirm with the course team** (section 4.8).

### 4.4 Query and response intelligence (Pillar 3)

- Query transformation measured against the raw query (rewriting, HyDE, decomposition, step-back).
- Request and response guardrails; faithfulness via LLM-as-judge or NLI; optional semantic cache with hit rate and latency savings (queries repeat heavily in developer search).

### 4.5 Structured bridge (Pillar 4)

- Metadata store in PostgreSQL (+ Qdrant). The brief excludes Text2SQL; the five-pillar rule requires a router and a structured query interface. See open item 2.

### 4.6 Evaluation (Pillar 5)

- 50+ held-out queries, MAP@10/20, NDCG@10, Recall@100, latency and coverage, the bonus metrics, ablations, human evaluation on 20+ queries, and a failure analysis.

### 4.7 Expected findings to confirm or refute

- 512- or 1024-dim is likely optimal. 256-dim may lose too much precision; 1536-dim is expensive at scale. Report the Pareto frontier.
- BM25 dominates error-specific queries (illustratively ~0.80 MAP@10 vs. ~0.50 for dense). Embeddings dominate conceptual queries (~0.75 vs. ~0.45).
- Recency boosting helps fast-moving fields but risks demoting timeless answers. The canonical-answer exception limits that damage.
- Cross-encoder re-ranking significantly improves version specificity.
- Hybrid chunking (Q+A chunk plus separately indexed, boosted code snippets) beats coarse and fine-grained chunking.

### 4.8 Open items to confirm with the course team

1. **Enrichment technique:** the brief says "no derivative artifacts", but the five-pillar rule demands one enrichment technique. MVP choice: metadata enrichment (recency, quality, closed/duplicate status, code extraction) as the baseline, plus one lightweight derivative artifact: a per-question "quick answer card" (title + extractive best snippet, or an LLM TL;DR when Ollama is present), indexed as an extra view and measured for retrieval lift. Confirm whether metadata enrichment alone is acceptable.
2. **Text-to-SQL:** the brief says "no Text2SQL" but the structured-bridge pillar asks for a router and a structured query interface. MVP choice: template-based NL-to-SQL over the metadata store (not free-form generation). Confirm that it is acceptable.
3. **GraphRAG and RAPTOR:** excluded by the brief; not planned. Duplicate and tag links could form a small graph if a stretch goal is wanted.
4. **Test set size:** the brief has 30 queries; the cross-pillar rule asks for 50+. MVP does 30, stretch to 50. Confirm which counts.
5. **Coverage goal:** the brief reads "Goal: > 98" with the percent sign missing. Assumed 98%.
6. **Brief facts to verify:** compressed vs. uncompressed dump sizes (170 GB vs. 500 GB); the free/torrent distribution of the dump; the `text-embedding-3` pricing (the brief attributes $0.02 per 1M tokens to the "large" model) and dimensions (it calls `text-embedding-3-small` "512-dim"); and whether duplicate links live in a separate file in the dump.
7. **Label validity:** vote-based labels reflect popularity, not necessarily correctness or version fit. A small manual check is planned. Confirm whether additional human labels are needed.
8. **Matryoshka dims:** 1024/1536 need the paid OpenAI models; the MVP substitutes local dimensions.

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
 SO dump (Posts.xml) ─► stream parse ─► sample (stratified) ─► PostgreSQL metadata store
        │                                                           │
        ├─► chunker (coarse | fine | hybrid; code blocks separate) ─┤
        │                                                           ▼
        │                          PostgreSQL full-text search/BM25 index     Qdrant (MiniLM-L12, Matryoshka model)
 query ─► request guardrail (injection, off-topic, secret redaction)
       ─► router (error | conceptual | version | howto-code | structured | mixed)
       ─► query transform (error normalisation, version intent, optional HyDE)
       ─► BM25 top-20 + dense top-20 ─► RRF ─► metadata scoring (recency, votes, closed, dup redirect)
       ─► cross-encoder + version scorer (top-20) ─► abstain check
       ─► [structured path: template NL-to-SQL ─► filter candidates]
       ─► answer card (code first, extractive) ─► optional LLM synthesis with citations
       ─► response guardrail (verbatim code, citations, attribution) ─► UI + scoreboard
```

Suggested stack: Python 3.11, `lxml`/`xml.etree` streaming parser, PostgreSQL, `sentence-transformers`, `qdrant-client`, `rank_bm25` (fallback), `cross-encoder/ms-marco-MiniLM-L-12-v2`, Streamlit or Gradio, optional Ollama, `pytest`, `make`. Full-scale options: Weaviate, Elasticsearch, PostgreSQL + Qdrant.

## 6. Datasets and models (from the brief)

- Stack Exchange Data Dump: <https://archive.org/details/stackexchange> (gzipped XML; CC BY-SA 4.0; updated quarterly; Stack Overflow only for this capstone; free 7-day-old snapshot vs. torrent for the current dump: verify).
- Recommended full subset: score > 0, 2011 onward (~10M questions, ~20M answers).
- Embeddings: OpenAI `text-embedding-3-large` (Matryoshka; recommended for quality, paid) and `text-embedding-3-small` (cheaper); open-source `sentence-transformers/all-MiniLM-L12-v2`, `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`.
- Re-ranker: `cross-encoder/ms-marco-MiniLM-L-12-v2` (HuggingFace Hub, free).
- Retrieval stores: Pinecone, Weaviate, Elasticsearch + BM25, PostgreSQL + Qdrant.
- **MVP substitutions (not in the brief):** a local Matryoshka-capable embedding model (e.g. `nomic-embed-text-v1.5`; verify) instead of OpenAI embeddings; optional L-6 cross-encoder for latency; Qdrant + PostgreSQL full-text search instead of a managed store; Ollama for the optional LLM.

## 7. Risks and mitigations

| Risk                                               | Mitigation                                                                                                                     |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| Dump is huge; download and parsing too slow        | Stream-parse and stop at the sample quota; hosted pre-sampled file by script; prebuilt index artifact; `SMOKE=1` path          |
| CPU embedding time too long                        | Small models, batching, resumable cache, sample size scaled to ~20K; report the extrapolation instead of running at full scale |
| Re-ranker blows the 200 ms budget                  | Top-20 only, L-6 variant, a documented fast mode, and honest per-stage latency reporting                                       |
| Subset lacks the answer to a demo query            | Tag whitelist for the representative queries; report the "answer present in subset" rate; abstain rather than guess            |
| Vote-based labels are noisy or biased to old posts | Manual spot-check, separate version-specific labels, discuss the limitation openly                                             |
| Recency boost demotes canonical answers            | The brief's canonical exception (views > 10K and accepted); measure the canonical-surfacing metric                             |
| Generated code that is wrong or invented           | Extractive default; verbatim-code check; unsupported code suppressed; LLM optional                                             |
| Secrets or PII in pasted traces                    | Redaction before logging or any LLM call; tests with fake secrets                                                              |
| Licence breach                                     | CC BY-SA attribution on each answer, no data redistribution, download by script                                                |
| Live demo failure                                  | Prebuilt index, offline mode, 2-minute backup recording, scripted queries with cached results as a fallback                    |
| Overselling the business numbers                   | Label the "scrolling tax" figures as illustrative, with editable assumptions, and keep them separate from the measured metrics |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                                                                                                                                                                              |
| ----- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| MVP   | A live 5–10 minute laptop demo (CPU, 16 GB) shows the router, hybrid retrieval, recency and version-aware re-ranking, code-first answers, guardrails with attribution, and a structured query path, with a scoreboard that measurably beats a BM25 baseline, an ablation table, and one-command setup. |
| Full  | All 5 experiments reported on the 500K-pair subset with extrapolation to 23M, 50+ held-out queries, the bonus metrics, human evaluation, a documented failure analysis, and a resolved enrichment and structured-bridge approach.                                                                      |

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

Use these specialist roles for Stack Overflow Oracle:

1. **PLAN_AGENT:** error/concept/version routing, code extraction, answer synthesis, secret redaction and duplicate handling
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

## Queue-based production decision: Stack Overflow Oracle

### Queue assessment

**Recommended production choice:** RabbitMQ primary for task jobs; Kafka optional only for replayable community-event streams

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
    Work[Stack Overflow Oracle workload] --> Q1{Continuous high-volume event stream?}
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
