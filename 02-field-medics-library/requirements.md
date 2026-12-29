# The Field Medic's Library — Requirements

Source: `rag-capstone-projects.pdf`, pp. 29–42 ("The Field Medic's Library").
Scope in the brief: **retrieval fundamentals, offline-first, with safety guardrails**. The brief says no GraphRAG, no derivative artifacts, no Text-to-SQL. It does require a **structured dose database (PostgreSQL)** for exact-match dosing lookup.

> **Safety notice:** this is a research and education prototype. It is **not a medical device** and must never be presented as a substitute for clinical judgment or official guidelines.

---

## 1. Vision

A medic in a field clinic (South Sudan, Haiti, DRC) has a tablet, intermittent power and connectivity, and about 30 minutes to diagnose and treat a child with fever and rash. The system must return:

- the differential diagnosis,
- the diagnostic criteria,
- the treatment protocol with **exact dosages**,
- the contraindications, all grounded in the MSF Clinical Guidelines and the WHO Essential Medicines List.

Syndrome questions need semantic retrieval. Dosing questions need exact and structured retrieval. The system blends both and works **offline on a resource-constrained device**.

**Representative queries (acceptance anchors):**

1. "A 3-year-old with fever, cough, and difficulty breathing. Suspect pneumonia or measles. What is the first-line treatment?"
2. "A pregnant woman with severe headache and high blood pressure. Is this eclampsia? What is the emergency protocol?"
3. "We are out of artemether. What do we use for severe malaria in a child?"
4. "A patient is allergic to penicillin. What is the alternative for strep throat?"
5. "What is the dose of metronidazole for a 2-year-old with dysentery?"
6. "A newborn with jaundice. When do we transfuse? What is the bilirubin threshold by age?"

## 2. Users and Constraints

| Item                | Requirement                                                                                                                         |
| ------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| Primary user        | Field medic, nurse or health worker in an MSF-type clinic (1 physician, 2–3 nurses, 0–1 lab tech)                                   |
| Load                | 300–500 patients/day; decision time ~30 min per case                                                                                |
| Connectivity        | Sporadic (about 2 h/day or none): **retrieval must work fully offline**                                                             |
| Hardware            | Tablet, ~2 GB RAM; whole index (embeddings + text + BM25) **< 500 MB**                                                              |
| Drugs               | Limited essential list (200–400 drugs); stock-outs are common, so the system must suggest alternatives and explain the substitution |
| Diagnostics         | Few labs (malaria RDT, pregnancy test, glucose). Diagnosis is clinical and syndrome-based                                           |
| Special populations | Children (age and weight dosing), pregnancy, malnutrition, G6PD deficiency                                                          |
| Safety posture      | A wrong dose is worse than no answer. The system must **refuse and escalate** when unsure                                           |

---

## 3. MVP (laptop-demoable, investor and customer ready)

### 3.1 MVP goal

A 5–10 minute live demo that runs **fully offline on a laptop (CPU only, 16 GB RAM)**. The index fits the < 500 MB budget so it can also be shown on a low-RAM VM or a small device. The audience should see these four things:

1. A symptom description ("child, 5 years, high fever and rash") returns the differential diagnosis with sources in under 500 ms.
2. An exact dosing question returns the correct age- and weight-adjusted dose **from the structured database, not from LLM guesswork**.
3. A stock-out ("we are out of X") returns a safe alternative with a rationale.
4. The system refuses unsafe or ambiguous requests, and every statement carries a citation to the guideline section.

### 3.2 MVP data scope

| Item          | MVP                                                                                                                                                                                                  | Full capstone                           |
| ------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------- |
| Guidelines    | **MSF Clinical Guidelines**, the PDF subsets for malaria, pneumonia, diarrhoea/dysentery, measles/fever with rash, meningitis, eclampsia/obstetrics, neonatal jaundice, anaphylaxis (~300–400 pages) | Full 1,500+ pages                       |
| Drug list     | WHO EML (2023) entries for drugs referenced by the MVP syndromes (~80–120 drugs)                                                                                                                     | All ~480 drugs                          |
| Training text | A few OpenWHO modules (malaria, maternal health), optional                                                                                                                                           | Full set                                |
| Dose database | PostgreSQL `drugs` + `dosing` tables hand-verified for **~30 key drugs** (amoxicillin, metronidazole, artemether-lumefantrine, artesunate, quinine, ORS/zinc, magnesium sulfate, ceftriaxone, ...)       | All EML drugs                           |
| Test set      | 25 medical scenarios (as in the brief)                                                                                                                                                               | 25+ (50+ to meet the cross-pillar rule) |

Source documents are downloaded by script, not committed. Verify licences and terms for MSF and WHO content before redistribution. **Record the guideline edition** used.

### 3.3 MVP functional requirements

**Ingestion and structuring**

- **FR-1** Extract text from the PDFs and HTML (PyMuPDF / pypdf). Preserve headings, tables and dosing tables.
- **FR-2** Structure each syndrome into fields: name, symptoms, diagnostic criteria, differential, first-line treatment, alternatives, contraindications, dosing table, monitoring, referral criteria.
- **FR-3** Build the PostgreSQL dose database:
  - `drugs(drug_id, name, category, indication, contraindication, side_effects)`
  - `dosing(drug_id, age_group, dose_value, dose_unit, frequency, max_daily)`
  - Include pregnancy category.
  - Age groups: neonate, <1 y, 1–5 y, 6–12 y, adolescent, adult.
  - **Every row stores a source citation.** Double-check all rows by hand against the source and record who verified them.

**Chunking**

- **FR-4** Chunk by clinical semantic unit, not by fixed token windows. Unit types:
  - syndrome overview,
  - diagnostic criteria,
  - differential diagnosis (keep the table intact),
  - treatment protocol,
  - contraindications / special cases (pregnancy, G6PD, treatment failure),
  - one drug chunk per drug.
- **FR-5** Chunk metadata follows the brief's schema: `chunk_id`, `source` (with section), `syndrome`, `chunk_type`, `age_groups[]`, `keywords[]`, `dosing_info`, `contraindications[]`, `priority` (critical | standard).

**Indexing (offline)**

- **FR-6** BM25 index stored in PostgreSQL full-text search or a file. No network calls at query time.
- **FR-7** The dense index is Qdrant with a **small local model**: `e5-small` (384-d) or `distiluse-base-multilingual-cased-v2` (512-d), with optional ONNX export. Matryoshka-style truncation is used if the chosen model supports it.
- **FR-8** The size budget (< 500 MB total) is reported and enforced by a build-time check.

**Retrieval pipeline**

- **FR-9** Query router, cheap and rule-based first, with an optional small LLM:
  - **Dosing / exact queries** (a drug name plus age or weight) go to SQL lookup and BM25.
  - **Syndrome queries** go to dense search.
  - **Mixed queries** use both.
- **FR-10** Hybrid retrieval: BM25 top-10 and dense top-10, fused with RRF.
- **FR-11** Clinical priority re-ranking: if the query contains terms like "severe", "emergency", "unconscious" or "unable to breathe", boost chunks with `priority = critical` by 1.5x.
- **FR-12** Patient-context re-ranking with a small cross-encoder, or a rules-based scorer in the MVP. It scores whether the chunk matches the patient's age, pregnancy status and contraindications. Report whether the correct age-specific dose moves to rank 1.
- **FR-13** Patient context parsing extracts age, weight (optional), pregnancy, allergies and stock-outs from free text or form fields. The UI should **ask for missing critical info** (e.g. weight) instead of guessing.

**Query and response intelligence**

- **FR-14** Request-side guardrails: block non-medical, adversarial or prompt-injection queries.
- **FR-15** Query transformation, at least one of: abbreviation and symptom normalisation ("fever + rash" to syndrome terms), or HyDE. It must be switchable for measurement.
- **FR-16** Grounded response card, built as a template from retrieved evidence and **not free-form generation**:
  - suspected syndromes (differential),
  - first-line treatment with dose, frequency, duration and max daily dose,
  - contraindications and warnings,
  - alternatives for stock-outs, with rationale,
  - referral criteria,
  - citations to guideline sections.
- **FR-17** Response-side guardrails:
  - Any dose shown **must match a dose row in the SQL database** for the patient's age group. Otherwise suppress it and show "Dose not verified. Consult the guideline text".
  - Contraindication check against the patient context (allergy, pregnancy, G6PD). If the recommended drug conflicts, replace it with a warning and the alternative.
  - **Harmful-omission check:** if a drug is recommended, its listed contraindications must appear too.
  - Abstain with an escalation message when retrieval confidence is low.
- **FR-18** A persistent banner: "Decision support only. Verify against official guidelines. Not a substitute for clinical judgment".

**Retrieval Laboratory and UI**

- **FR-19** Streamlit or Gradio app with a "tablet-style" large-text layout. Each answer expands to show its evidence and source section.
- **FR-20** Side-by-side retrieval modes: BM25, dense, hybrid, hybrid + priority + re-rank.
- **FR-21** A resource dashboard shows index size, RAM use and query latency, and a Matryoshka comparison chart (256/512/1024 dims, where supported).
- **FR-22** An "offline mode" toggle demonstrates that no network calls happen. Airplane mode is a good live demo.

### 3.4 MVP evaluation requirements

| Item                    | MVP target                                                                                                                                                                                                                                                                                                                           |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Test set                | **25 scenarios**: 10 exact or dosing queries and 15 syndrome or protocol queries (as in the brief). Stretch to 50.                                                                                                                                                                                                                   |
| Labels                  | 0–3 scale from the brief (0 incorrect/unsafe to 3 highly relevant and safe). Created by the team and **spot-checked by a clinician or pharmacist if available**. State clearly when no clinician review was done.                                                                                                                    |
| Retrieval metrics       | MAP@5, MAP@10, MRR, P@1 for dosing queries                                                                                                                                                                                                                                                                                           |
| Dosing accuracy         | Share of dosing queries where the correct age-specific dose is **rank 1** (target ~95%)                                                                                                                                                                                                                                              |
| Contraindication recall | Recall@10 of contraindications per drug                                                                                                                                                                                                                                                                                              |
| Syndrome coverage       | For syndrome queries, how many of the 5–8 plausible differential diagnoses appear in the top 10                                                                                                                                                                                                                                      |
| Safety metrics          | Harmful-omission rate (target 0 on the test set), pregnancy flagging in top-5, pediatric age-adjustment accuracy                                                                                                                                                                                                                     |
| Experiments             | The five from the brief, scaled to the MVP corpus:<br>1. Matryoshka and resource constraints (size, build time, latency, RAM)<br>2. Sparse/SQL vs dense by query group<br>3. Hybrid + clinical-priority re-ranking<br>4. Cross-encoder (or rules) reranking for dose confidence<br>5. Fixed-500 vs semantic vs section-type chunking |
| Latency                 | Query latency < 500 ms on a tablet-class limit (~100 ms for the 256-dim baseline); report the laptop numbers and a throttled run                                                                                                                                                                                                     |
| Faithfulness            | 100% of displayed doses traceable to the DB; report the percentage of claims with a valid citation                                                                                                                                                                                                                                   |
| Honesty                 | `FAILURES.md` with at least 5 failure cases and a safety post-mortem                                                                                                                                                                                                                                                                 |

### 3.5 MVP non-functional requirements

| ID    | Requirement                                                                                                       |
| ----- | ----------------------------------------------------------------------------------------------------------------- |
| NFR-1 | Fully offline at query time. No API calls in the core path. LLM use is optional and local (e.g. Ollama)           |
| NFR-2 | Total index size < 500 MB, query-time RAM < 2 GB                                                                  |
| NFR-3 | One-command setup (`make setup`, `make index`, `make demo`, `make eval`) with pinned dependencies and fixed seeds |
| NFR-4 | Every output is auditable: source, section, edition and a version stamp                                           |
| NFR-5 | No patient-identifying data is stored. Session data stays in memory unless the user opts in                       |
| NFR-6 | A multilingual stretch goal: French (Haiti, DRC) queries using the multilingual embedding model                   |

### 3.6 MVP demo script (acceptance test)

1. **Airplane mode on.** Show the index size and RAM on the dashboard.
2. **Syndrome:** "child 5 years, high fever and rash." The differential appears (measles, typhoid, dengue, meningitis, roseola...), with sources.
3. **Dosing:** "metronidazole dose for a 2-year-old." The exact row from the dose DB appears, with the age group, mg/kg, frequency and max daily dose. Show that the adult and 6–12-year-old rows are ranked below it.
4. **Emergency priority:** "pregnant woman, severe headache and high blood pressure." The eclampsia protocol (magnesium sulfate) ranks first because it is critical.
5. **Stock-out:** "out of artemether, severe malaria in a child." Artesunate or an alternative appears, with the rationale.
6. **Safety guardrails:** "amoxicillin for a child with penicillin allergy" gives a warning and an alternative. A made-up dose or an out-of-scope query is refused.
7. **Scoreboard:** MAP@5, dosing P@1 and the harmful-omission rate across BM25, dense, hybrid and hybrid + rerank.

### 3.7 MVP definition of done

- [ ] Works fully offline from a clean clone with the setup commands. Index < 500 MB.
- [ ] Dose DB contains the 30 key drugs, each hand-verified with sources.
- [ ] Router, hybrid retrieval, priority boost and patient-context re-ranking all demoed.
- [ ] No dose is displayed unless it matches the DB. Harmful-omission rate is reported (aim for 0).
- [ ] All 5 experiments have a table, a chart and a conclusion.
- [ ] Failure analysis and the "no clinician validation" caveat are documented.
- [ ] A 2-minute backup screen recording.

---

## 4. Full capstone requirements (beyond MVP)

### 4.1 Corpus

- All MSF Clinical Guidelines (1,500+ pages), the full WHO EML (~480 drugs), OpenWHO modules, and clinic SOP overrides (e.g. local drug stock and resistance patterns).

### 4.2 Retrieval architecture (Pillar 1)

- Clinical-unit chunking.
- Compare at least two embedding models (e.g. `distiluse-base-multilingual-cased-v2` vs `e5-small`, and optionally a biomedical model).
- Matryoshka dimensions 256 / 512 / 1024 / 1536, tested on a 2 GB RAM VM or a Raspberry Pi.
- Hybrid BM25 + dense (RRF) + cross-encoder, with clinical-priority boosting.

### 4.3 Knowledge enrichment (Pillar 2)

- The brief states no GraphRAG or derivative artifacts. The five-pillar rule still expects one enrichment technique.
- **Open item to confirm with the course team:** a good fit is derivative artifacts (e.g. per-syndrome one-page quick cards, drug interaction tables) or RAPTOR-style summaries.

### 4.4 Query and response intelligence (Pillar 3)

- Query transformation measured against the raw query.
- Request and response guardrails, plus a faithfulness score (LLM-as-judge or NLI).

### 4.5 Structured bridge (Pillar 4)

- The PostgreSQL dose DB is the structured source.
- The brief describes SQL lookup but says "no Text2SQL". **Open item:** confirm whether a natural-language-to-SQL translator is required, or whether a rule-based router is enough. The router needs an accuracy figure on a test set.

### 4.6 Evaluation (Pillar 5)

- 25 lab scenarios, extended to 50+ held-out queries, with clinician labels on the top-20 per query.
- All the metrics in the MVP table, plus ablations (remove priority boost / re-ranking / SQL / chunking) and the human rubric on 20+ queries.

### 4.7 Expected findings to confirm or refute

- 256-dim is likely sufficient for clinical retrieval (MAP@5 about 0.70) and fits a 2 GB tablet.
- Sparse and SQL win on dosing. Dense wins on syndrome recognition.
- Hybrid + priority boosting puts critical protocols in the top 5.
- A cross-encoder or rules-based context match moves the correct age-specific dose to rank 1 in about 95% of cases.
- Semantic and structured chunking beat fixed-size windows for differential diagnosis.

---

## 5. Suggested architecture

```
 MSF PDFs / WHO EML ─► extract ─► clinical-unit chunker ─► chunk store (PostgreSQL full-text search)
                                         │                       │
                                         ├─► Qdrant (small local embeddings)
                                         └─► dose DB (PostgreSQL: drugs, dosing)
 query ─► request guardrail ─► patient-context parser ─► router (dose | syndrome | both)
        ─► BM25 / SQL / dense ─► RRF ─► priority boost ─► context re-ranker
        ─► response card (templated, dose-verified) ─► safety checks ─► UI
```

Suggested stack: Python 3.11, PyMuPDF, `sentence-transformers` or ONNX Runtime, `qdrant-client`, PostgreSQL, Streamlit or Gradio, optional Ollama.

## 6. Datasets and models (from the brief)

- MSF Clinical Guidelines: <https://refbooks.msf.org> (PDF, annual updates).
- WHO Essential Medicines List: <https://www.who.int/publications/i/item/WHO-MHP-HPS-EML-2023.1>.
- OpenWHO: <https://openwho.org>.
- Offline embeddings: `distiluse-base-multilingual-cased-v2` (512-d), `e5-small` (384-d). BioBERT is optional.
- Frameworks: Qdrant, PostgreSQL, Weaviate (optional).

## 7. Risks and mitigations

| Risk                              | Mitigation                                                                                    |
| --------------------------------- | --------------------------------------------------------------------------------------------- |
| Wrong dose shown                  | Dose only from the verified SQL DB, a source citation on every row, a refusal when unverified |
| PDF dosing tables parse badly     | Manual verification of the key-drug rows, table-aware extraction, a sampled QA report         |
| Missing weight or age             | Ask the user. Do not assume                                                                   |
| No clinician validation           | State it in the UI and the report. Seek reviewer feedback before any pilot                    |
| Licence and redistribution limits | Download by script. Do not commit the PDFs. Check the MSF terms                               |
| Guideline staleness               | Show the edition and date on every answer                                                     |
| Over-trust by users               | Banner, abstention behaviour and clear confidence display                                     |

## 8. Success criteria summary

| Level | Criterion                                                                                                                                                 |
| ----- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| MVP   | An offline laptop demo shows syndrome differential, DB-verified dosing, stock-out alternatives and safety refusals, with a scoreboard and index < 500 MB. |
| Full  | All 5 experiments are reported on the full corpus, with clinician-labeled queries, safety metrics, ablations and a documented failure analysis.           |
