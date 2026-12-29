# The Open Casebook — Requirements

Source: `rag-capstone-projects.pdf`, pp. 15–27 ("The Open Casebook").
Scope in the brief: **retrieval fundamentals only**. No GraphRAG, no derivative artifacts, no Text-to-SQL.

---

## 1. Vision

Legal aid lawyers, solo practitioners and law students cannot afford Westlaw or LexisNexis. They need to find relevant, binding precedent in minutes, not hours.

The Open Casebook is a RAG system over free, public-domain U.S. case law (Harvard Caselaw Access Project). It focuses on Illinois state courts and the Seventh Circuit / N.D. Ill. It returns verifiable, fully cited precedents.

**Representative query (acceptance anchor):**

> "I have a tenant in a Chicago apartment who refuses to pay rent because the heating is broken. The landlord claims the tenant breached the lease; the tenant claims the landlord breached the duty of habitability. What Illinois cases apply?"

## 2. Users and Constraints

| Item          | Requirement                                                                                   |
| ------------- | --------------------------------------------------------------------------------------------- |
| Primary user  | Legal aid lawyer with ~30 minutes before a court appearance                                   |
| Jurisdiction  | Illinois (Cook County focus); extensible to others                                            |
| Courts        | Illinois Supreme Court, Illinois Appellate Court, Cook County Circuit, 7th Circuit, N.D. Ill. |
| Authority     | Binding (Illinois, 7th Cir. for federal) must rank above persuasive (out-of-state)            |
| Currency      | Prefer recent law; flag old cases that may be superseded                                      |
| Verifiability | Every case shown carries full citation, year, court and a link to the source text             |

---

## 3. MVP (laptop-demoable, investor and customer ready)

### 3.1 MVP goal

A 5–10 minute live demo, **fully offline-capable on a single laptop (16 GB RAM, no GPU)**. A non-lawyer audience can see these four things:

1. A plain-English legal question returns the right Illinois cases in under 2 seconds.
2. Keyword-only search misses cases that the hybrid search finds.
3. Binding Illinois authority appears first, with verifiable citations.
4. The system measurably beats a plain keyword search, shown on a live scoreboard.

### 3.2 MVP data scope

| Item            | MVP                                                                                                                                           | Full capstone  |
| --------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | -------------- |
| Corpus          | **~5,000–10,000 Illinois cases**, focused on housing, landlord/tenant, contract and consumer law, plus ~500 Seventh Circuit / N.D. Ill. cases | ~220,000 cases |
| Source          | Harvard CAP bulk data (`static.case.law`, Illinois reporters; the API in the brief may be retired, so use bulk download)                      | Same           |
| Fallback source | CourtListener bulk export (Illinois + 7th Cir.)                                                                                               | Same           |
| Storage         | < 5 GB on disk, committed as a reproducible build script and **not** as raw data                                                              | Larger         |

The demo subset must be pre-built so the demo needs **no network** beyond an optional LLM.

### 3.3 MVP functional requirements

**Ingestion and chunking**

- **FR-1** A script downloads and filters cases by jurisdiction, date (>= 1900) and subject area. It extracts case ID, citation, court, date, text, classification and jurisdiction.
- **FR-2** Structure-aware chunking splits opinions into headnote, facts, holding, reasoning and dissent. A heuristic or regex plus an LLM fallback is acceptable.
  - Reasoning is split into ~1000-token chunks with 200-token overlap.
  - Facts are split if they exceed 2000 tokens.
- **FR-3** Every chunk stores this metadata: `case_id`, `citation`, `court`, `date`, `section_type`, `jurisdiction`, `subject_area[]`, `headnote`.

**Indexing**

- **FR-4** The sparse index is BM25 (`rank_bm25`, or Tantivy/Whoosh for speed). Boost the citation and holding fields.
- **FR-5** The dense index is FAISS (local, in-memory), built from a CPU-friendly open model:
  - Default: `BAAI/bge-small-en-v1.5` or `all-MiniLM-L6-v2`.
  - Compare against LegalBERT (`zlucia/legalbert`) or OpenAI `text-embedding-3-large` as an optional model.
- **FR-6** Matryoshka dimensions are supported. Use a Matryoshka-capable model (e.g. `nomic-embed-text-v1.5`, or OpenAI `text-embedding-3-*` with `dimensions=`). Build indexes at **256 / 512 / 1024** dimensions, and at 1536 only if the model supports it.

**Retrieval pipeline (cascade)**

- **FR-7** BM25 returns top-20.
- **FR-8** Dense search returns top-20 (default 1024-dim, or the model's native size).
- **FR-9** Reciprocal Rank Fusion with k=60 merges the two lists.
- **FR-10** A cross-encoder re-ranks the fused top-20. Use a small CPU-viable model, e.g. `cross-encoder/ms-marco-MiniLM-L-6-v2` or `BAAI/bge-reranker-base`. Do not use `qnli-deberta-large`.
- **FR-11** Authority-aware re-weighting applies after re-ranking:
  - Boost binding courts (Illinois courts, 7th Cir.).
  - Mildly boost recency.
  - Demote out-of-state cases to "persuasive".
  - Show the weights in the UI.

**Query and response**

- **FR-12** Request-side guardrail: reject off-topic, non-legal or adversarial queries (e.g. a prompt-injection attempt, "write me a poem") with a polite message before retrieval.
- **FR-13** Basic query transformation: query rewriting or HyDE through an LLM (local via Ollama, or API). It must be switchable so its lift can be measured.
- **FR-14** Results are shown as case cards with:
  - the full citation, court, year and a "Binding / Persuasive" badge;
  - the matched section type (Holding, Reasoning, etc.);
  - the matched text with the key passage highlighted;
  - a link to the source on case.law.
- **FR-15** An optional grounded summary ("Answer") is generated from retrieved chunks only.
  - Every sentence carries a `[n]` citation to a retrieved chunk.
  - The system refuses to answer when evidence is insufficient: "No sufficiently relevant Illinois authority found."
- **FR-16** Response-side guardrail: no case name or citation may appear in the output unless it exists in the retrieved set. This prevents hallucinated citations.

**The Retrieval Laboratory (the demo centerpiece)**

- **FR-17** A UI tab (Streamlit or Gradio) runs a query through four modes side by side:
  1. BM25
  2. Dense
  3. Hybrid (RRF)
  4. Hybrid + cross-encoder
- **FR-18** A UI tab shows a stored **Matryoshka Pareto chart**: MAP@10 vs latency vs index size at each dimension.
- **FR-19** A UI tab shows a stored **chunking comparison**: fixed-512 vs semantic vs structure-aware.

### 3.4 MVP evaluation requirements

Scaled-down versions of the five experiments in the brief. All must run from one command, e.g. `make eval`, and produce a markdown and PNG report.

| Item             | MVP target                                                                                                                                                      |
| ---------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Test queries     | **20 queries** (as in the brief): housing, contracts, family, consumer, premises liability. Pillar 5 asks for a 50+ query set, so stretch to 50 if time allows. |
| Relevance labels | 0–3 scale. Seed with LLM-as-judge on the top-20 pooled results, then **spot-check at least 5 queries by hand**. State this limitation openly in the report.     |
| Metrics          | MAP@10, NDCG@10, Recall@20 (Recall@100 is a stretch goal), MRR, per-stage latency                                                                               |
| Experiment 1     | Matryoshka 256/512/1024: MAP@10, latency, bytes/vector                                                                                                          |
| Experiment 2     | BM25 vs dense: identify at least 2 queries where each wins                                                                                                      |
| Experiment 3     | Hybrid RRF vs each alone: report the improvement factor                                                                                                         |
| Experiment 4     | Re-ranker lift on MAP@10 and re-rank latency for 20 candidates                                                                                                  |
| Experiment 5     | Three chunking strategies compared on MAP@10, average chunk size, chunks per case                                                                               |
| Faithfulness     | If the answer generator is built: percentage of sentences with a valid citation, and citation-existence rate                                                    |
| Honesty          | `FAILURES.md` lists at least 5 failing queries with a diagnosis                                                                                                 |

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                                         |
| ----- | ----------------------------------------------------------------------------------------------------------------------------------- |
| NFR-1 | Runs on macOS/Linux, CPU only, 16 GB RAM, with no paid service required. LLM features degrade gracefully when no LLM is configured. |
| NFR-2 | Hybrid retrieval plus re-ranking has end-to-end p95 latency **< 2 s** at MVP scale (re-ranking 20 candidates on CPU < 1 s).         |
| NFR-3 | One-command setup (`make setup`, `make index`, `make demo`) with pinned dependencies.                                               |
| NFR-4 | Deterministic and reproducible: fixed seeds, versioned config, cached embeddings.                                                   |
| NFR-5 | Total index and build time on a laptop < 60 minutes.                                                                                |
| NFR-6 | Public-domain data only. No PII beyond what appears in published opinions.                                                          |
| NFR-7 | A visible disclaimer: "Research aid, not legal advice. Verify all citations."                                                       |

### 3.6 MVP demo script (acceptance test)

1. **Hook:** ask the representative heating / habitability query. Cases appear with binding badges and citations in under 2 seconds.
2. **Why hybrid:** ask "What happens when a landlord doesn't fix broken heating?" BM25 misses cases that use "duty to repair" or "habitability", while dense finds them.
3. **Why keywords still matter:** search an exact citation or a rare term. BM25 wins and dense drifts.
4. **Authority:** show a New York case demoted to "persuasive" while an Illinois appellate case is ranked first.
5. **Guardrails:** type a prompt-injection or off-topic query and show it blocked. Then show the fabricated-citation check.
6. **Scoreboard:** show the MAP@10 comparison (BM25 → dense → hybrid → hybrid + reranker) and the Matryoshka Pareto chart.
7. **Close:** state the cost per query (~$0 locally) and the path to 220k cases.

### 3.7 MVP definition of done

- [ ] Demo runs end to end offline on a laptop from a clean clone, using the 3 setup commands.
- [ ] All 4 retrieval modes are comparable side by side in the UI.
- [ ] Hybrid + re-rank MAP@10 beats BM25-only on the 20-query set, **or** the report honestly explains why not.
- [ ] Matryoshka, chunking and re-ranker experiments each have a table, a chart and a one-paragraph conclusion.
- [ ] Guardrails (request side and fabricated-citation check) are demonstrated.
- [ ] `FAILURES.md` and the labeling limitations are documented.
- [ ] A 2-minute screen recording backs up the live demo.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus

- All Illinois state decisions from 1900 on (~180k) plus 7th Cir. and N.D. Ill. (~40k), about 220k cases.
- Citing/cited relationships kept as metadata.

### 4.2 Retrieval architecture (Pillar 1)

- Structure-aware chunking (headnote / facts / holding / reasoning / dissent).
- Compare at least two embedding models, e.g. `text-embedding-3-large` vs LegalBERT and a general open model. Report the domain quality.
- Matryoshka dimensions 256 / 512 / 1024 / 1536 over the full corpus.
- Hybrid BM25 + dense with RRF (k=60), followed by cross-encoder re-ranking.
- Vector store options: FAISS, Weaviate or Pinecone.

### 4.3 Knowledge enrichment (Pillar 2)

- The brief explicitly excludes GraphRAG and derivative artifacts. The five-pillar rule still expects at least one enrichment technique.
- **Open item to confirm with the course team:** a lightweight RAPTOR-style case-level summary is the natural choice if required.

### 4.4 Query and response intelligence (Pillar 3)

- Query transformation (rewrite / HyDE / decomposition), measured against the raw query.
- Request-side and response-side guardrails.
- Grounded answers with citations, and faithfulness checking (LLM-as-judge or NLI).

### 4.5 Structured bridge (Pillar 4)

- The brief states "no Text2SQL" for this project. Case metadata (court, date, subject, citations) can still back a structured filter or router. Confirm the requirement with the instructors.

### 4.6 Evaluation (Pillar 5)

- 20-query lab set from the brief, extended to **50+** held-out queries.
- Expert relevance labels (0–3) on the top-100 per query by law students or lawyers.
- Metrics: MAP@10/20, NDCG@10, Recall@100, MRR, latency, **Citation Consistency**. The last checks whether cases citing the top result also return relevant results.
- Faithfulness score, human rubric on 20+ queries, ablation study (remove re-ranking / hybrid / query transformation / structure-aware chunking), and failure analysis.

### 4.7 Expected findings to confirm or refute

- A Pareto curve in which 256-dim is ~3–5x faster than 1536-dim at lower MAP@10, with ~1024-dim as the sweet spot.
- BM25 wins on exact terms and citations. Embeddings win on paraphrase and principle-based queries.
- Hybrid > either alone. Cross-encoder re-ranking adds roughly a high-single-digit MAP@10 lift.
- Structure-aware chunking > semantic > fixed-size.

---

## 5. Suggested architecture

```
 case.law bulk data ──► filter/parse ──► structure-aware chunker ──► metadata store (SQLite)
                                                │
                           ┌────────────────────┴───────────────────┐
                           ▼                                        ▼
                    BM25 index                       Dense index (FAISS, Matryoshka dims)
                           └──────────────┬─────────────────────────┘
 query ─► request guardrail ─► (rewrite/HyDE) ─► RRF fusion ─► cross-encoder ─► authority re-weighting
                                                                            │
                                         grounded answer + citation verifier ─► UI (Streamlit/Gradio)
```

Suggested stack: Python 3.11, `sentence-transformers`, `faiss-cpu`, `rank_bm25` or Tantivy, SQLite, Streamlit or Gradio, optional Ollama for the local LLM.

## 6. Datasets and models (from the brief)

- Primary: Harvard Caselaw Access Project (`case.law`), CC0.
- Alternatives: CourtListener bulk data, Justia, Google Scholar Opinions.
- Embeddings: `text-embedding-3-large`, `zlucia/legalbert`, `all-MiniLM-L6-v2`. MVP additions: `bge-small-en-v1.5`, `nomic-embed-text-v1.5`.
- Cross-encoders: `cross-encoder/qnli-deberta-large`, `castorini/rankzilla-qnli-en` for the full run. The MVP uses a lighter MiniLM or bge reranker.
- Vector stores: FAISS (MVP), Weaviate or Pinecone (full).

## 7. Risks and mitigations

| Risk                                                      | Mitigation                                                                    |
| --------------------------------------------------------- | ----------------------------------------------------------------------------- |
| CAP API changes or rate limits                            | Use the bulk download or CourtListener; cache locally                         |
| Opinion section boundaries are not marked in the raw text | Heuristics plus LLM fallback; report the segmentation accuracy on a sample    |
| No expert labels available for the demo                   | LLM-as-judge plus a manual spot-check; disclose the limitation                |
| CPU latency of the re-ranker                              | Re-rank only the top-20; use a small model; measure and report                |
| Legal-advice liability                                    | Disclaimer; citations always link to the source; refuse when evidence is weak |
| "Binding vs persuasive" is simplistic                     | Rules-based on court hierarchy and jurisdiction; document its limits          |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                           |
| ----- | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| MVP   | A live laptop demo shows hybrid + re-rank beating BM25 on a 20-query scoreboard, with binding-authority ranking, verified citations and guardrails. |
| Full  | All 5 experiments are reported on 220k cases with 50+ labeled queries, an ablation study and a failure analysis.                                    |
