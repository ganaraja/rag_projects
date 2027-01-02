#!/usr/bin/env python3
"""Propagate the pagination + caching work from 02-field-medics-library to 03-17.

The sibling projects are near-identical: they differ only by project-specific
substitutions (authority labels, class names, ports, env prefixes, UI copy). So
the changes are applied as anchored replacements, with each project's own strings
read out of the file being edited and substituted back into the replacement text.

Usage:
    python3 propagate.py <project-dir> [--dry-run]
"""

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "02-field-medics-library"

failures: list[str] = []


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def apply(path: Path, replacements: list[tuple[str, str]], dry_run: bool) -> None:
    """Apply exact anchored replacements, failing loudly if an anchor is missing.

    Idempotent: an anchor that is already gone while its replacement is present is
    treated as already applied, so the codemod can be safely re-run on a project
    that was partially patched.
    """
    text = read(path)
    for index, (old, new) in enumerate(replacements, start=1):
        count = text.count(old)
        if count == 1:
            text = text.replace(old, new)
        elif count == 0 and new in text:
            continue
        else:
            failures.append(f"{path}: anchor {index} matched {count} times (expected 1)")
            return
    if not dry_run:
        path.write_text(text, encoding="utf-8")


# --------------------------------------------------------------------------- #
# backend/app/cache.py  — project-independent, copied verbatim
# --------------------------------------------------------------------------- #
def copy_verbatim(project: Path, dry_run: bool) -> None:
    shutil.copyfile(SOURCE / "backend/app/cache.py", project / "backend/app/cache.py")
    # styles.css is byte-identical across every project, so copy rather than edit.
    shutil.copyfile(SOURCE / "frontend/src/styles.css", project / "frontend/src/styles.css")


# --------------------------------------------------------------------------- #
# backend/app/rag.py
# --------------------------------------------------------------------------- #
RAG_IMPORTS_OLD = """import time
import uuid
from collections.abc import Iterable

from rank_bm25 import BM25Okapi

from .embeddings import cosine, hash_embed, tokenize
"""

RAG_IMPORTS_NEW = """import logging
import time
import uuid
from collections.abc import Iterable

from rank_bm25 import BM25Okapi

from .cache import SearchCache
from .embeddings import cosine, hash_embed, tokenize
from .fixture_store import corpus_fingerprint, load_fixture_chunks

logger = logging.getLogger(__name__)
"""

RAG_CORPUS_OLD = """    def __init__(self, chunks: list[dict], vector_store=None):
        self.chunks = chunks
        self.vector_store = vector_store
        self.tokenized = [
            self._tokens(chunk["text"] + " " + " ".join(chunk["subject_area"])) for chunk in chunks
        ]
        self.bm25 = BM25Okapi(self.tokenized) if chunks else None
"""

RAG_CORPUS_NEW = """    def __init__(self, chunks: list[dict], vector_store=None):
        self.vector_store = vector_store
        self._build(chunks)

    def _build(self, chunks: list[dict]) -> None:
        self.chunks = chunks
        self.tokenized = [
            self._tokens(chunk["text"] + " " + " ".join(chunk["subject_area"])) for chunk in chunks
        ]
        self.bm25 = BM25Okapi(self.tokenized) if chunks else None

    def rebuild(self, chunks: list[dict]) -> None:
        \"\"\"Swap in a new corpus and reindex it. Mutates in place so holders of a
        reference to this object see the update without rewiring.\"\"\"
        self._build(chunks)
"""

RAG_BM25_OLD = """        ranked = sorted(zip(self.chunks, scores), key=lambda item: item[1], reverse=True)
"""

RAG_BM25_NEW = """        # Break score ties on chunk_id. Hash embeddings and BM25 both produce exact
        # ties, and an unstable order would make offset paging return the same
        # chunk on two different pages.
        ranked = sorted(
            zip(self.chunks, scores),
            key=lambda item: (-float(item[1]), item[0]["chunk_id"]),
        )
"""

RAG_DENSE_OLD = """            ranked.append((chunk, score))
        ranked.sort(key=lambda item: item[1], reverse=True)
"""

RAG_DENSE_NEW = """            ranked.append((chunk, score))
        ranked.sort(key=lambda item: (-float(item[1]), item[0]["chunk_id"]))
"""

RAG_HYBRID_OLD = """        ranked_ids = sorted(rank_map, key=rank_map.get, reverse=True)[:limit]
"""

RAG_HYBRID_NEW = """        ranked_ids = sorted(rank_map, key=lambda cid: (-rank_map[cid], cid))[:limit]
"""

RAG_RERANK_OLD = """        candidates.sort(key=lambda item: item["rerank_score"], reverse=True)
"""

RAG_RERANK_NEW = """        candidates.sort(key=lambda item: (-item["rerank_score"], item["chunk_id"]))
"""

# The service class opening differs only by class name, so the anchor stops at the
# signature and the new text continues with the project's own class name.
RAG_SERVICE_OLD = """    def __init__(self, chunks: list[dict], vector_store=None):
        self.corpus = FixtureCorpus(chunks, vector_store=vector_store)

    def guardrail(self, question: str) -> dict:
"""

RAG_SERVICE_NEW = """    def __init__(
        self,
        chunks: list[dict],
        vector_store=None,
        cache: SearchCache | None = None,
        fingerprint_fn=corpus_fingerprint,
        reload_fn=load_fixture_chunks,
    ):
        self.corpus = FixtureCorpus(chunks, vector_store=vector_store)
        self.cache = cache if cache is not None else SearchCache()
        # Injectable so tests can simulate a corpus change without rewriting the
        # fixture file on disk.
        self._fingerprint_fn = fingerprint_fn
        self._reload_fn = reload_fn
        # Fingerprint of the corpus these results were computed against.
        self._fingerprint = fingerprint_fn()

    def _refresh_corpus(self) -> None:
        \"\"\"Rebuild the corpus in place when the underlying data has changed.

        Invalidating the cache alone is not enough. The process holds a corpus
        snapshot and a BM25 index built when it started, so without a rebuild a
        newly indexed chunk stays invisible and stale entries are simply replaced
        by equally stale ones. Rebuilding in place keeps the objects that
        `main.py` captured at import time pointing at current data.
        \"\"\"
        current = self._fingerprint_fn()
        if current == self._fingerprint:
            return
        try:
            chunks = self._reload_fn()
        except Exception as exc:
            # Keep serving the previous snapshot rather than failing the request.
            logger.warning("Corpus reload failed, keeping current snapshot: %s", exc)
            return
        self.corpus.rebuild(chunks)
        self.cache.invalidate()
        self._fingerprint = current
        logger.info("Corpus reloaded: %d chunks", len(chunks))

    def guardrail(self, question: str) -> dict:
"""

RAG_SEARCH_OLD = """    def search(self, question: str, modes: Iterable[str], limit: int = 10) -> tuple[list[dict], dict]:
        started = time.perf_counter()
        modes = list(modes)
        mode_results = []
        for mode in modes:
            mode_start = time.perf_counter()
            if mode == "bm25":
                cases = self.corpus.bm25_search(question, limit)
            elif mode == "dense":
                cases = self.corpus.dense_search(question, limit)
            elif mode == "reranked":
                cases = self.corpus.reranked_search(question, limit)
            else:
                cases = self.corpus.hybrid_search(question, limit)
            mode_results.append({
                "mode": mode,
                "cases": cases,
                "latency_ms": round((time.perf_counter() - mode_start) * 1000),
            })

        reranked = next((m["cases"] for m in mode_results if m["mode"] == "reranked"), None)
        if reranked is None:
            reranked = self.corpus.reranked_search(question, limit)
        answer = self.compose_answer(question, reranked)
        trace = {
            "request_id": str(uuid.uuid4()),
            "total_latency_ms": round((time.perf_counter() - started) * 1000),
            "retrieval_modes": list(modes),
            "model_mode": "template-only",
        }
        return mode_results, {**trace, "answer": answer, "citations": [item["citation"] for item in reranked[:3]]}
"""

RAG_SEARCH_NEW = """    def search(
        self,
        question: str,
        modes: Iterable[str],
        limit: int = 10,
        offset: int = 0,
    ) -> tuple[list[dict], dict]:
        started = time.perf_counter()
        modes = list(modes)
        # Probe one row past the requested page so `has_more` is exact on the last
        # page too. Without the sentinel a full final page would look like it had a
        # successor and the UI would render a dead "next" button.
        window = offset + limit + 1
        # Refresh before keying: a corpus change must take effect before the cache
        # is consulted, or a lookup could hit an entry computed against old data.
        self._refresh_corpus()
        fingerprint = self._fingerprint
        # The fingerprint is part of the key, so a result computed before a corpus
        # change can never be returned after it: the lookup simply misses.
        cache_key = (fingerprint, tuple(modes), question, offset, limit) if fingerprint else None

        if cache_key is not None:
            cached = self.cache.get(cache_key)
            if cached is not None:
                mode_results, cached_answer, cached_citations = cached
                trace = {
                    "request_id": str(uuid.uuid4()),
                    "total_latency_ms": round((time.perf_counter() - started) * 1000),
                    "retrieval_modes": list(modes),
                    "model_mode": "template-only",
                    "cache": "hit",
                }
                return (
                    mode_results,
                    {**trace, "answer": cached_answer, "citations": list(cached_citations)},
                )

        mode_results = []
        for mode in modes:
            mode_start = time.perf_counter()
            # Retrieve the whole window (offset + page) so paging never reshuffles
            # the ranking, then slice the requested page out of it.
            if mode == "bm25":
                cases = self.corpus.bm25_search(question, window)
            elif mode == "dense":
                cases = self.corpus.dense_search(question, window)
            elif mode == "reranked":
                cases = self.corpus.reranked_search(question, window)
            else:
                cases = self.corpus.hybrid_search(question, window)
            mode_results.append({
                "mode": mode,
                "cases": cases[offset:offset + limit],
                "latency_ms": round((time.perf_counter() - mode_start) * 1000),
                "total": len(cases),
                "offset": offset,
                "page_size": limit,
                "has_more": len(cases) > offset + limit,
            })

        # The answer is always composed from the top of the ranking, not from the
        # requested page, so paging through evidence cannot change the synthesis.
        reranked = next((m["cases"] for m in mode_results if m["mode"] == "reranked"), None)
        if reranked is None or offset:
            reranked = self.corpus.reranked_search(question, limit)
        answer = self.compose_answer(question, reranked)
        citations = [item["citation"] for item in reranked[:3]]

        if cache_key is not None:
            # Store copies: the returned structures are handed to callers that may
            # mutate them (the API layer filters and re-pages), and a shared
            # reference would let one request corrupt another's cache entry.
            self.cache.put(
                cache_key,
                (
                    [dict(result) for result in mode_results],
                    answer,
                    tuple(citations),
                ),
            )

        trace = {
            "request_id": str(uuid.uuid4()),
            "total_latency_ms": round((time.perf_counter() - started) * 1000),
            "retrieval_modes": list(modes),
            "model_mode": "template-only",
            "cache": "miss" if cache_key is not None else "disabled",
        }
        return mode_results, {**trace, "answer": answer, "citations": citations}
"""


def patch_rag(project: Path, dry_run: bool) -> None:
    apply(
        project / "backend/app/rag.py",
        [
            (RAG_IMPORTS_OLD, RAG_IMPORTS_NEW),
            (RAG_CORPUS_OLD, RAG_CORPUS_NEW),
            (RAG_BM25_OLD, RAG_BM25_NEW),
            (RAG_DENSE_OLD, RAG_DENSE_NEW),
            (RAG_HYBRID_OLD, RAG_HYBRID_NEW),
            (RAG_RERANK_OLD, RAG_RERANK_NEW),
            (RAG_SERVICE_OLD, RAG_SERVICE_NEW),
            (RAG_SEARCH_OLD, RAG_SEARCH_NEW),
        ],
        dry_run,
    )


# --------------------------------------------------------------------------- #
# backend/app/schemas.py
# --------------------------------------------------------------------------- #
SCHEMAS_MODES_OLD = """class SearchModeResult(BaseModel):
    mode: str
    cases: list[dict]
    latency_ms: int
"""

SCHEMAS_MODES_NEW = """class SearchModeResult(BaseModel):
    mode: str
    cases: list[dict]
    latency_ms: int
    # `total` is the number of matches visible in the retrieved window, so it is an
    # upper bound rather than the corpus-wide count. `has_more` is exact.
    total: int = 0
    offset: int = 0
    page_size: int = 0
    has_more: bool = False
"""

SCHEMAS_REQ_OLD = """    max_results: int = Field(default=10, ge=1, le=50)
    generate_answer: bool = True
"""

SCHEMAS_REQ_NEW = """    max_results: int = Field(default=10, ge=1, le=50)
    generate_answer: bool = True
    # Offset paging. `max_results` remains the page size so existing callers keep
    # their current behaviour (offset defaults to 0).
    offset: int = Field(default=0, ge=0, le=10_000)
"""


def patch_schemas(project: Path, dry_run: bool) -> None:
    apply(
        project / "backend/app/schemas.py",
        [
            (SCHEMAS_MODES_OLD, SCHEMAS_MODES_NEW),
            (SCHEMAS_REQ_OLD, SCHEMAS_REQ_NEW),
        ],
        dry_run,
    )


# --------------------------------------------------------------------------- #
# backend/app/main.py
# --------------------------------------------------------------------------- #
MAIN_READY_OLD = """        "qdrant": "ready" if qdrant_ok else "degraded-fixture-fallback",
    }
"""

MAIN_READY_NEW = """        "qdrant": "ready" if qdrant_ok else "degraded-fixture-fallback",
        "cache": rag_service.cache.stats(),
    }
"""

MAIN_RUN_OLD = """    state = await agent.run(request_id, request.question, request.modes)
"""

MAIN_RUN_NEW = """    state = await agent.run(
        request_id,
        request.question,
        request.modes,
        offset=request.offset,
        limit=request.max_results,
    )
"""

MAIN_TRACE_OLD = """            "mode_count": len(modes),
        },
    )
"""

MAIN_TRACE_NEW = """            "mode_count": len(modes),
            "offset": request.offset,
            "page_size": request.max_results,
            "cache": state.get("cache", "miss"),
        },
    )
"""


def patch_main(project: Path, dry_run: bool) -> None:
    apply(
        project / "backend/app/main.py",
        [
            (MAIN_READY_OLD, MAIN_READY_NEW),
            (MAIN_RUN_OLD, MAIN_RUN_NEW),
            (MAIN_TRACE_OLD, MAIN_TRACE_NEW),
        ],
        dry_run,
    )


# --------------------------------------------------------------------------- #
# backend/app/agent_graph.py
# --------------------------------------------------------------------------- #
AGENT_STATE_OLD = """    retrieval_modes: list[str]
    evidence: list[dict]
"""

AGENT_STATE_NEW = """    retrieval_modes: list[str]
    page_offset: int
    page_size: int
    evidence: list[dict]
"""

AGENT_STATE_TAIL_OLD = """    citations: list[str]
    safety_status: str
"""

AGENT_STATE_TAIL_NEW = """    citations: list[str]
    safety_status: str
    cache: str
"""

AGENT_RETRIEVE_OLD = """            state.get("retrieval_modes", ["bm25", "dense", "hybrid", "reranked"]),
            10,
        )
        state["evidence"] = modes
"""

AGENT_RETRIEVE_NEW = """            state.get("retrieval_modes", ["bm25", "dense", "hybrid", "reranked"]),
            state.get("page_size", 10),
            state.get("page_offset", 0),
        )
        state["evidence"] = modes
        state["cache"] = result.get("cache", "miss")
"""

AGENT_RUN_OLD = """    async def run(self, request_id: str, question: str, modes: list[str]) -> dict:
        state: AgentState = {
            "request_id": request_id,
            "question": question,
            "retrieval_modes": modes,
            "evidence": [],
            "citations": [],
        }
"""

AGENT_RUN_NEW = """    async def run(
        self,
        request_id: str,
        question: str,
        modes: list[str],
        offset: int = 0,
        limit: int = 10,
    ) -> dict:
        state: AgentState = {
            "request_id": request_id,
            "question": question,
            "retrieval_modes": modes,
            "page_offset": offset,
            "page_size": limit,
            "evidence": [],
            "citations": [],
        }
"""


def patch_agent_graph(project: Path, dry_run: bool) -> None:
    apply(
        project / "backend/app/agent_graph.py",
        [
            (AGENT_STATE_OLD, AGENT_STATE_NEW),
            (AGENT_STATE_TAIL_OLD, AGENT_STATE_TAIL_NEW),
            (AGENT_RETRIEVE_OLD, AGENT_RETRIEVE_NEW),
            (AGENT_RUN_OLD, AGENT_RUN_NEW),
        ],
        dry_run,
    )


# --------------------------------------------------------------------------- #
# backend/app/fixture_store.py
# --------------------------------------------------------------------------- #
FIXTURE_OLD = """import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = ROOT / "data" / "fixtures" / "records.json"


def load_fixture_chunks() -> list[dict]:
"""

FIXTURE_NEW = """import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = ROOT / "data" / "fixtures" / "records.json"


def corpus_fingerprint() -> str | None:
    \"\"\"Cheap identity for the indexed corpus.

    Retrieval results are cached against this value, so any change to the corpus
    that would alter a ranking produces a new fingerprint and retires the old
    entries. Returns None when the file cannot be read, in which case callers
    should not serve cached results at all.
    \"\"\"
    try:
        stat = FIXTURE_PATH.stat()
    except OSError:
        return None
    digest = hashlib.blake2b(digest_size=8)
    digest.update(str(stat.st_size).encode("utf-8"))
    # mtime_ns has nanosecond resolution, so an edit within the same second still
    # registers; a re-indexed file is never mistaken for the previous version.
    digest.update(str(stat.st_mtime_ns).encode("utf-8"))
    return digest.hexdigest()


def load_fixture_chunks() -> list[dict]:
"""


def patch_fixture_store(project: Path, dry_run: bool) -> None:
    apply(project / "backend/app/fixture_store.py", [(FIXTURE_OLD, FIXTURE_NEW)], dry_run)


# --------------------------------------------------------------------------- #
# backend/app/vector_store.py
# --------------------------------------------------------------------------- #
VECTOR_OLD = """        results = []
        for point in response.points:
            payload = dict(point.payload or {})
            payload["score"] = round(float(point.score), 6)
            payload["mode"] = "dense"
            results.append(payload)
        return results
"""

VECTOR_NEW = """        results = []
        for point in response.points:
            payload = dict(point.payload or {})
            payload["score"] = round(float(point.score), 6)
            payload["mode"] = "dense"
            results.append(payload)
        # Qdrant does not guarantee an order for equal scores, and hash embeddings
        # produce many exact ties. Sort here so offset paging is stable and a chunk
        # cannot appear on two consecutive pages.
        results.sort(key=lambda item: (-item["score"], item.get("chunk_id", "")))
        return results
"""


def patch_vector_store(project: Path, dry_run: bool) -> None:
    apply(project / "backend/app/vector_store.py", [(VECTOR_OLD, VECTOR_NEW)], dry_run)


# --------------------------------------------------------------------------- #
# backend/app/llm_provider.py — determinism for the query rewrite
# --------------------------------------------------------------------------- #
LLM_INIT_OLD = """        self.ollama_synthesis_timeout = settings.ollama_synthesis_timeout

    async def plan(self, question: str) -> dict:
        \"\"\"Analyze query and provide search rewrite and route.\"\"\"
        prompt = (
"""

LLM_INIT_NEW = """        self.ollama_synthesis_timeout = settings.ollama_synthesis_timeout
        # Query rewrites are cached per question. Paging re-issues the same
        # question, and a fresh rewrite would search a different query than the
        # one that produced page 1, so pages would overlap or skip results.
        self._plan_cache: dict[str, dict] = {}

    async def plan(self, question: str) -> dict:
        \"\"\"Analyze query and provide search rewrite and route.\"\"\"
        cached = self._plan_cache.get(question)
        if cached is not None:
            return cached
        result = await self._plan_uncached(question)
        self._plan_cache[question] = result
        return result

    async def _plan_uncached(self, question: str) -> dict:
        prompt = (
"""

LLM_PLAN_JSON_OLD = """                        "stream": False,
                        "format": "json",
                    },
"""

LLM_PLAN_JSON_NEW = """                        "stream": False,
                        "format": "json",
                        # Greedy decoding: the rewrite feeds retrieval, so a
                        # sampled rewrite would make paging inconsistent.
                        "options": {"temperature": 0},
                    },
"""

LLM_TEXT_OLD = """                        "stream": False,
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data.get("response", "").strip()
"""

LLM_TEXT_NEW = """                        "stream": False,
                        # Low temperature keeps the cited answer stable when the
                        # same question is re-asked while paging.
                        "options": {"temperature": 0.1},
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data.get("response", "").strip()
"""


def patch_llm_provider(project: Path, dry_run: bool) -> None:
    apply(
        project / "backend/app/llm_provider.py",
        [
            (LLM_INIT_OLD, LLM_INIT_NEW),
            (LLM_PLAN_JSON_OLD, LLM_PLAN_JSON_NEW),
            (LLM_TEXT_OLD, LLM_TEXT_NEW),
        ],
        dry_run,
    )


# --------------------------------------------------------------------------- #
# frontend/src/App.tsx
# --------------------------------------------------------------------------- #
APP_MODES_OLD = """interface ModeResult {
  mode: string;
  cases: RecordResult[];
  latency_ms: number;
}
"""

APP_MODES_NEW = """interface ModeResult {
  mode: string;
  cases: RecordResult[];
  latency_ms: number;
  total: number;
  offset: number;
  page_size: number;
  has_more: boolean;
}
"""

APP_HELPERS_OLD = """const API = "";

function providerLabel("""

APP_HELPERS_NEW = """const API = "";

const PAGE_SIZES = [5, 10, 25];

/** Case-insensitive substring match across the fields a reader scans. */
function matchesFilter(item: RecordResult, needle: string): boolean {
  if (!needle) return true;
  const haystack = [
    item.citation,
    item.authority,
    item.text,
    item.section_type,
    item.scope,
    item.date,
  ]
    .join(" ")
    .toLowerCase();
  return haystack.includes(needle.toLowerCase());
}

function providerLabel("""

APP_STATE_OLD = """  const [error, setError] = useState("");

  async function runSearch(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setResponse(null);
    try {
"""

APP_STATE_NEW = """  const [error, setError] = useState("");
  // One page cursor per retrieval mode, so paging bm25 results does not disturb
  // the dense column the reader is comparing against. The toolbar box filters all
  // columns at once.
  const [globalFilter, setGlobalFilter] = useState("");
  const [pages, setPages] = useState<Record<string, number>>({});
  const [pageSize, setPageSize] = useState(10);

  function resetResultView() {
    setGlobalFilter("");
    setPages({});
  }

  async function runSearch(event: FormEvent) {
    event.preventDefault();
    await submit(0, pageSize);
  }

  /** Shared request path for a fresh search and for a page-size change. */
  async function submit(offset: number, size: number) {
    setLoading(true);
    setError("");
    setResponse(null);
    resetResultView();
    try {
"""

APP_BODY_OLD = """          modes: ["bm25", "dense", "hybrid", "reranked"],
          generate_answer: true,
        }),
"""

APP_BODY_NEW = """          modes: ["bm25", "dense", "hybrid", "reranked"],
          generate_answer: true,
          max_results: size,
          offset,
        }),
"""

APP_GOTOPAGE_OLD = """    } finally {
      setLoading(false);
    }
  }

  return (
"""

APP_GOTOPAGE_NEW = """    } finally {
      setLoading(false);
    }
  }

  /** Fetch the next/previous page for one mode, keeping the other columns put. */
  async function goToPage(mode: string, offset: number) {
    if (offset < 0) return;
    setLoading(true);
    setError("");
    try {
      const result = await fetch(`${API}/api/v1/search`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question,
          modes: [mode],
          generate_answer: false,
          max_results: pageSize,
          offset,
        }),
      });
      if (!result.ok) throw new Error(`Search failed (${result.status})`);
      const next = (await result.json()) as SearchResponse;
      // The answer and citations come from the top of the ranking, so keep the
      // ones already on screen rather than letting a page fetch rewrite them.
      setResponse((current) =>
        current
          ? {
              ...current,
              modes: current.modes.map((existing) =>
                existing.mode === mode
                  ? (next.modes.find((candidate) => candidate.mode === mode) ??
                    existing)
                  : existing,
              ),
            }
          : next,
      );
      setPages((current) => ({ ...current, [mode]: offset }));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Search failed");
    } finally {
      setLoading(false);
    }
  }

  return (
"""

APP_TOOLBAR = """          <section className="results-toolbar">
            <div className="filter-row">
              <label htmlFor="filter">Filter results</label>
              <input
                id="filter"
                type="search"
                value={globalFilter}
                onChange={(event) => {
                  setGlobalFilter(event.target.value);
                  // Narrowing the set invalidates every cursor at once.
                  setPages({});
                }}
                placeholder="Authority, year, or phrase"
              />
              {globalFilter ? (
                <button
                  type="button"
                  className="ghost-button"
                  onClick={() => {
                    setGlobalFilter("");
                    setPages({});
                  }}
                >
                  Clear
                </button>
              ) : null}
            </div>
            <div className="page-size">
              <label htmlFor="page-size">Results per column</label>
              <select
                id="page-size"
                value={pageSize}
                onChange={(event) => {
                  const size = Number(event.target.value);
                  setPageSize(size);
                  setPages({});
                  // Re-query so the columns actually contain the new page size
                  // rather than relabelling a page fetched at the old size.
                  if (response?.guardrail.allowed) void submit(0, size);
                }}
              >
                {PAGE_SIZES.map((size) => (
                  <option key={size} value={size}>
                    {size}
                  </option>
                ))}
              </select>
            </div>
          </section>

          <section className="comparison-grid">
            {response.modes.map((mode) => {
              const visible = mode.cases.filter((item) =>
                matchesFilter(item, globalFilter),
              );
              const offset = pages[mode.mode] ?? 0;
              const hidden = mode.cases.length - visible.length;
              const filtering = globalFilter.length > 0;
              return (
                <article className="mode-column" key={mode.mode}>
                  <div className="mode-header">
                    <h2>{mode.mode}</h2>
                    <span>{mode.latency_ms} ms</span>
                  </div>

                  {visible.length === 0 ? (
                    <p className="empty-column" role="status">
                      {filtering
                        ? "No result on this page matches the filter."
                        : "No matches in this mode."}
                    </p>
                  ) : (
                    visible.map((item) => (
                      <article className="case-card" key={item.chunk_id}>
                        <div className="case-meta">
                          <span className="rank">
                            {mode.cases.indexOf(item) + 1 + offset}
                          </span>
                          <span
                            className={
                              item.authority_label === "__PRIMARY__"
                                ? "primary"
                                : "secondary"
                            }
                          >
                            {item.authority_label ?? "__FALLBACK__"}
                          </span>
                        </div>
                        <h3>{item.citation}</h3>
                        <p className="court">
                          {item.authority} · {item.date}
                        </p>
                        <p>{item.text}</p>
                        <a
                          href={item.source_url}
                          target="_blank"
                          rel="noreferrer"
                        >
                          Verify source
                        </a>
                      </article>
                    ))
                  )}

                  {hidden > 0 && (
                    <p className="filter-note">
                      {hidden} result{hidden === 1 ? "" : "s"} hidden by the
                      filter.
                    </p>
                  )}

                  {(offset > 0 || mode.has_more) && (
                    <nav className="pager" aria-label={`${mode.mode} pages`}>
                      <button
                        type="button"
                        className="ghost-button"
                        disabled={offset === 0 || loading}
                        onClick={() =>
                          goToPage(mode.mode, Math.max(0, offset - pageSize))
                        }
                      >
                        Prev
                      </button>
                      <span>Page {Math.floor(offset / pageSize) + 1}</span>
                      <button
                        type="button"
                        className="ghost-button"
                        disabled={!mode.has_more || loading}
                        onClick={() => goToPage(mode.mode, offset + pageSize)}
                      >
                        Next
                      </button>
                    </nav>
                  )}
                </article>
              );
            })}
          </section>"""


def patch_app(project: Path, dry_run: bool) -> None:
    path = project / "frontend/src/App.tsx"
    text = read(path)

    # Read this project's authority labels out of the block being replaced, so the
    # new markup keeps the project's own vocabulary.
    primary = re.search(r'item\.authority_label === "([^"]+)"', text)
    fallback = re.search(r'item\.authority_label \?\? "([^"]+)"', text)
    if not primary or not fallback:
        failures.append(f"{path}: could not find authority labels")
        return

    grid_start = text.index('          <section className="comparison-grid">')
    grid_end = text.index("          </section>", grid_start) + len("          </section>")
    grid_old = text[grid_start:grid_end]

    toolbar = (
        APP_TOOLBAR
        .replace("__PRIMARY__", primary.group(1))
        .replace("__FALLBACK__", fallback.group(1))
    )

    text = text[:grid_start] + toolbar + text[grid_end:]
    # `goToPage` ends with the same `} finally { setLoading(false); } } return (`
    # tail as `submit`, so the anchor is not unique once the helper exists. Guard
    # on the function itself rather than relying on anchor uniqueness.
    already_has_pager = "async function goToPage" in text
    replacements = [
        (APP_MODES_OLD, APP_MODES_NEW),
        (APP_HELPERS_OLD, APP_HELPERS_NEW),
        (APP_STATE_OLD, APP_STATE_NEW),
        (APP_BODY_OLD, APP_BODY_NEW),
    ]
    if not already_has_pager:
        replacements.append((APP_GOTOPAGE_OLD, APP_GOTOPAGE_NEW))

    for index, (old, new) in enumerate(replacements, start=1):
        count = text.count(old)
        if count == 1:
            text = text.replace(old, new)
        elif count == 0 and new in text:
            continue
        else:
            failures.append(f"{path}: anchor {index} matched {count} times (expected 1)")
            return

    if not dry_run:
        path.write_text(text, encoding="utf-8")
    _ = grid_old


# --------------------------------------------------------------------------- #
# Backend tests — appended, label-agnostic
# --------------------------------------------------------------------------- #
BACKEND_TESTS = '''

QUERY = "QUERY_PLACEHOLDER"


class _Fingerprint:
    """Stand-in for the corpus fingerprint so tests can simulate a corpus change."""

    def __init__(self, value: str | None = "v1"):
        self.value = value

    def __call__(self):
        return self.value


def _chunk(chunk_id: str, text: str) -> dict:
    return {
        "chunk_id": chunk_id,
        "record_id": chunk_id.split("-")[0],
        "citation": f"Test Source, {chunk_id}",
        "authority": "WHO",
        "scope": "Global",
        "date": "2020-01-01",
        "subject_area": ["test"],
        "section_type": "guideline",
        "text": text,
        "source_url": "https://example.org",
    }


def test_paging_returns_page_metadata_and_no_overlap():
    service = SERVICE(load_fixture_chunks())
    first, _ = service.search(QUERY, ["reranked"], limit=3, offset=0)
    second, _ = service.search(QUERY, ["reranked"], limit=3, offset=3)

    assert first[0]["offset"] == 0
    assert second[0]["offset"] == 3
    assert first[0]["page_size"] == 3
    assert len(first[0]["cases"]) == 3
    assert first[0]["has_more"] is True
    first_ids = {case["chunk_id"] for case in first[0]["cases"]}
    second_ids = {case["chunk_id"] for case in second[0]["cases"]}
    assert not first_ids & second_ids


def test_has_more_is_false_on_a_page_that_ends_the_ranking():
    service = SERVICE(load_fixture_chunks())
    last, _ = service.search(QUERY, ["reranked"], limit=5, offset=5)
    assert last[0]["has_more"] is False


def test_past_the_end_returns_an_empty_page_without_error():
    service = SERVICE(load_fixture_chunks())
    empty, _ = service.search(QUERY, ["reranked"], limit=5, offset=50)
    assert empty[0]["cases"] == []
    assert empty[0]["has_more"] is False


def test_paging_is_stable_against_the_unpaged_ranking():
    service = SERVICE(load_fixture_chunks())
    full = service.corpus.reranked_search(QUERY, 10)
    window, _ = service.search(QUERY, ["reranked"], limit=4, offset=4)
    assert [case["chunk_id"] for case in window[0]["cases"]] == [
        case["chunk_id"] for case in full[4:8]
    ]


def test_answer_is_composed_from_the_top_of_the_ranking_when_paged():
    service = SERVICE(load_fixture_chunks())
    _, first = service.search(QUERY, ["reranked"], limit=3, offset=0)
    _, deeper = service.search(QUERY, ["reranked"], limit=3, offset=6)
    assert first["answer"] == deeper["answer"]
    assert first["citations"] == deeper["citations"]


def test_ranking_is_deterministic_across_repeated_calls():
    """Ties must break on chunk_id, or paging returns a chunk on two pages."""
    service = SERVICE(load_fixture_chunks())
    for mode in ("bm25", "dense", "hybrid", "reranked"):
        orders = [
            [case["chunk_id"] for case in service.search(QUERY, [mode], limit=10)[0][0]["cases"]]
            for _ in range(5)
        ]
        assert all(order == orders[0] for order in orders), mode


def test_pages_never_repeat_a_chunk_across_the_whole_ranking():
    service = SERVICE(load_fixture_chunks())
    seen: list[str] = []
    for offset in range(0, 10, 3):
        page, _ = service.search(QUERY, ["reranked"], limit=3, offset=offset)
        seen.extend(case["chunk_id"] for case in page[0]["cases"])
    assert len(seen) == len(set(seen))


def test_repeated_search_is_served_from_cache():
    from app.cache import SearchCache

    cache = SearchCache()
    service = SERVICE(load_fixture_chunks(), cache=cache, fingerprint_fn=_Fingerprint())
    _, first = service.search(QUERY, ["reranked"], limit=5, offset=0)
    _, second = service.search(QUERY, ["reranked"], limit=5, offset=0)

    assert first["cache"] == "miss"
    assert second["cache"] == "hit"
    assert cache.hits == 1


def test_cached_result_matches_an_uncached_one():
    from app.cache import SearchCache

    chunks = load_fixture_chunks()
    cached = SERVICE(chunks, cache=SearchCache(), fingerprint_fn=_Fingerprint())
    cached.search(QUERY, ["bm25", "reranked"], limit=5, offset=0)
    warm, _ = cached.search(QUERY, ["bm25", "reranked"], limit=5, offset=0)

    cold, _ = SERVICE(chunks, fingerprint_fn=_Fingerprint()).search(
        QUERY, ["bm25", "reranked"], limit=5, offset=0
    )
    assert [m["cases"] for m in warm] == [m["cases"] for m in cold]


def test_different_pages_are_cached_separately():
    from app.cache import SearchCache

    cache = SearchCache()
    service = SERVICE(load_fixture_chunks(), cache=cache, fingerprint_fn=_Fingerprint())
    service.search(QUERY, ["reranked"], limit=3, offset=0)
    _, second = service.search(QUERY, ["reranked"], limit=3, offset=3)
    assert second["cache"] == "miss"


def test_corpus_change_invalidates_cached_results():
    from app.cache import SearchCache

    cache = SearchCache()
    fingerprint = _Fingerprint("v1")
    service = SERVICE(
        load_fixture_chunks(),
        cache=cache,
        fingerprint_fn=fingerprint,
        reload_fn=load_fixture_chunks,
    )
    service.search(QUERY, ["reranked"], limit=5, offset=0)
    assert cache.stats()["size"] == 1

    fingerprint.value = "v2"
    _, after = service.search(QUERY, ["reranked"], limit=5, offset=0)

    assert after["cache"] == "miss"
    assert cache.invalidations == 1
    assert cache.stats()["size"] == 1


def test_newly_indexed_chunk_is_retrievable_and_not_screened_by_cache():
    """The core freshness guarantee: a new record must appear, not a stale page."""
    from app.cache import SearchCache

    cache = SearchCache()
    fingerprint = _Fingerprint("v1")
    corpus = [_chunk("fm-001-guideline", "Fever requires assessment for danger signs.")]
    new_corpus = corpus + [
        _chunk("fm-002-guideline", "Fever triage must record hydration before referral.")
    ]

    service = SERVICE(
        corpus, cache=cache, fingerprint_fn=fingerprint, reload_fn=lambda: new_corpus
    )
    first, _ = service.search("fever triage hydration", ["bm25"], limit=10, offset=0)
    assert [c["chunk_id"] for c in first[0]["cases"]] == ["fm-001-guideline"]

    fingerprint.value = "v2"
    after, trace = service.search("fever triage hydration", ["bm25"], limit=10, offset=0)

    ids = [c["chunk_id"] for c in after[0]["cases"]]
    assert "fm-002-guideline" in ids
    assert trace["cache"] == "miss"
    assert ids[0] == "fm-002-guideline"


def test_corpus_reload_failure_keeps_serving_previous_snapshot():
    from app.cache import SearchCache

    fingerprint = _Fingerprint("v1")

    def boom():
        raise RuntimeError("corpus unreadable")

    service = SERVICE(
        [_chunk("fm-001-guideline", "Fever requires assessment.")],
        cache=SearchCache(),
        fingerprint_fn=fingerprint,
        reload_fn=boom,
    )
    fingerprint.value = "v2"
    results, _ = service.search("fever assessment", ["bm25"], limit=5, offset=0)
    assert [c["chunk_id"] for c in results[0]["cases"]] == ["fm-001-guideline"]


def test_cache_is_disabled_when_fingerprint_is_unavailable():
    from app.cache import SearchCache

    cache = SearchCache()
    service = SERVICE(load_fixture_chunks(), cache=cache, fingerprint_fn=_Fingerprint(None))
    _, first = service.search(QUERY, ["reranked"], limit=5, offset=0)
    _, second = service.search(QUERY, ["reranked"], limit=5, offset=0)
    assert first["cache"] == "disabled"
    assert second["cache"] == "disabled"
    assert cache.stats()["size"] == 0


def test_cache_evicts_least_recently_used_entry():
    from app.cache import SearchCache

    cache = SearchCache(capacity=2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.get("a")          # "a" is now the most recently used.
    cache.put("c", 3)       # Should evict "b", not "a".

    assert cache.get("a") == 1
    assert cache.get("b") is None
    assert cache.get("c") == 3
    assert cache.evictions == 1


def test_cache_entries_expire_after_ttl():
    from app.cache import SearchCache

    cache = SearchCache(ttl_seconds=0.01)
    cache.put("a", 1)
    time.sleep(0.02)
    assert cache.get("a") is None
    assert cache.evictions == 1
'''


def patch_backend_tests(project: Path, dry_run: bool) -> None:
    path = project / "backend/tests/test_rag.py"
    text = read(path)

    if "test_repeated_search_is_served_from_cache" in text:
        return  # already applied

    service = re.search(r"from app\.rag import (\w+)", text)
    if not service:
        failures.append(f"{path}: could not find the service import")
        return
    # Reuse this project's own eval query so the ranking assertions stay meaningful.
    query = re.search(r'bm25_search\("([^"]+)"', text)
    if not query:
        failures.append(f"{path}: could not find a sample query")
        return

    if "import time" not in text.split("\n\n")[0]:
        text = text.replace(
            "from app.fixture_store import load_fixture_chunks",
            "import time\n\nfrom app.fixture_store import load_fixture_chunks",
            1,
        )

    addition = (
        BACKEND_TESTS
        .replace("QUERY_PLACEHOLDER", query.group(1))
        .replace("SERVICE", service.group(1))
    )
    if not dry_run:
        path.write_text(text.rstrip("\n") + "\n" + addition, encoding="utf-8")


# --------------------------------------------------------------------------- #
# Frontend tests — appended, label-agnostic
# --------------------------------------------------------------------------- #
FRONTEND_TESTS = '''

/** A page of results that overflows the default page size, for pager tests. */
interface RecordResult {
  chunk_id: string;
  citation: string;
  authority: string;
  scope: string;
  date: string;
  section_type: string;
  text: string;
  source_url: string;
  score: number;
  rerank_score?: number;
  authority_label?: string;
}

function makeCase(index: number): RecordResult {
  return {
    chunk_id: `fm-00${index}-guideline`,
    citation:
      index === 1
        ? "WHO IMCI Chart Booklet, 2014, p. 12"
        : `MSF Clinical Guidelines, 2020, Ch. ${index}`,
    authority: index === 1 ? "WHO" : "MSF",
    scope: "Global",
    date: index === 1 ? "2014-01-01" : "2020-01-01",
    section_type: "guideline",
    text:
      index === 1
        ? "A child with fever and a rash must be assessed for danger signs."
        : `Dengue warning sign variant number ${index} for comparison.`,
    source_url: "https://example.org",
    score: 1,
    authority_label: "Authoritative",
  } as RecordResult;
}

const manyResults = {
  ...response,
  modes: [
    {
      mode: "reranked",
      latency_ms: 4,
      total: 14,
      offset: 0,
      page_size: 10,
      has_more: true,
      cases: Array.from({ length: 10 }, (_, index) => makeCase(index + 1)),
    },
    {
      mode: "bm25",
      latency_ms: 3,
      total: 10,
      offset: 0,
      page_size: 10,
      has_more: false,
      cases: Array.from({ length: 10 }, (_, index) => makeCase(index + 1)),
    },
  ],
};

function mockSearch(payload: unknown) {
  global.fetch = jest.fn().mockResolvedValue({
    ok: true,
    status: 200,
    json: async () => payload,
  } as unknown as Response);
}

async function runInitialSearch() {
  const user = userEvent.setup();
  render(<App />);
  await user.type(
    screen.getByLabelText(/research question/i),
    "child with fever and rash danger signs",
  );
  await user.click(screen.getByRole("button", { name: /search/i }));
  await screen.findByText(/__EYEBROW__/i);
  return user;
}

test("hides the pager when a column fits on one page", async () => {
  await runInitialSearch();
  expect(
    screen.queryByRole("navigation", { name: /reranked pages/i }),
  ).toBeNull();
});

test("offers a next page when a column overflows", async () => {
  mockSearch(manyResults);
  await runInitialSearch();
  expect(
    screen.getByRole("navigation", { name: /reranked pages/i }),
  ).toBeInTheDocument();
  expect(screen.getByRole("button", { name: /next/i })).toBeEnabled();
  expect(screen.getByRole("button", { name: /prev/i })).toBeDisabled();
});

test("requests the following page for one column only", async () => {
  mockSearch(manyResults);
  const user = await runInitialSearch();

  // Re-read global.fetch after mockSearch: it replaces the mock, so a reference
  // captured earlier would point at the previous, already-settled call.
  mockSearch({ ...manyResults, modes: [manyResults.modes[0]] });
  const fetchMock = global.fetch as jest.Mock;

  await user.click(screen.getByRole("button", { name: /next/i }));

  await waitFor(() => expect(fetchMock).toHaveBeenCalled());
  const body = JSON.parse(fetchMock.mock.calls[0][1].body);
  expect(body.offset).toBe(10);
  expect(body.modes).toEqual(["reranked"]);
  expect(body.generate_answer).toBe(false);
});

test("filters the visible results from the toolbar box", async () => {
  mockSearch(manyResults);
  const user = await runInitialSearch();

  await user.type(screen.getByLabelText(/filter results/i), "rash");

  expect(screen.getAllByText(/WHO IMCI Chart Booklet/i)).toHaveLength(2);
  expect(
    screen.queryByText(/MSF Clinical Guidelines, 2020, Ch\\. 2/i),
  ).toBeNull();
});

test("reports when the filter hides results", async () => {
  mockSearch(manyResults);
  const user = await runInitialSearch();

  await user.type(screen.getByLabelText(/filter results/i), "rash");

  expect(
    screen.getAllByText(/9 results hidden by the filter/i).length,
  ).toBeGreaterThan(0);
});

test("shows a status message when the filter matches nothing", async () => {
  mockSearch(manyResults);
  const user = await runInitialSearch();

  await user.type(screen.getByLabelText(/filter results/i), "zzz-no-match");

  expect(
    await screen.findAllByText(/No result on this page matches the filter/i),
  ).toHaveLength(2);
});

test("has no per-column search box", async () => {
  mockSearch(manyResults);
  await runInitialSearch();

  expect(screen.queryByLabelText(/search within .* results/i)).toBeNull();
  expect(screen.queryByPlaceholderText(/search in column/i)).toBeNull();
});

test("sends the chosen page size to the API", async () => {
  mockSearch(manyResults);
  const user = await runInitialSearch();

  mockSearch(manyResults);
  const fetchMock = global.fetch as jest.Mock;

  await user.selectOptions(screen.getByLabelText(/results per column/i), "25");

  await waitFor(() => expect(fetchMock).toHaveBeenCalled());
  const body = JSON.parse(fetchMock.mock.calls[0][1].body);
  expect(body.max_results).toBe(25);
});
'''


def patch_frontend_tests(project: Path, dry_run: bool) -> None:
    path = project / "frontend/tests/App.test.tsx"
    text = read(path)

    if "offers a next page when a column overflows" in text:
        return  # already applied

    # `waitFor` may not be imported yet in every project.
    if "waitFor" not in text.split("\n")[0]:
        text = text.replace(
            'import { render, screen } from "@testing-library/react";',
            'import { render, screen, waitFor } from "@testing-library/react";',
            1,
        )

    # The answer-panel eyebrow copy differs per project ("Grounded guidance" vs
    # "Grounded answer"), so read it from the component rather than hardcoding it.
    app = read(project / "frontend/src/App.tsx")
    panel = app[app.index('className="answer-panel"'):]
    eyebrow = re.search(r'<p className="eyebrow">([^<]+)</p>', panel)
    if not eyebrow:
        failures.append(f"{path}: could not find the answer-panel eyebrow")
        return
    addition = FRONTEND_TESTS.replace("__EYEBROW__", eyebrow.group(1).strip())

    if not dry_run:
        path.write_text(text.rstrip("\n") + "\n" + addition, encoding="utf-8")


# --------------------------------------------------------------------------- #
def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry_run = "--dry-run" in sys.argv
    if not args:
        print("usage: propagate.py <project-dir> [--dry-run]")
        return 2

    project = Path(args[0]).resolve()
    if not project.is_dir():
        print(f"not a directory: {project}")
        return 2
    if project == SOURCE:
        print("refusing to patch the source project")
        return 2

    copy_verbatim(project, dry_run)
    patch_rag(project, dry_run)
    patch_schemas(project, dry_run)
    patch_main(project, dry_run)
    patch_agent_graph(project, dry_run)
    patch_fixture_store(project, dry_run)
    patch_vector_store(project, dry_run)
    patch_llm_provider(project, dry_run)
    patch_app(project, dry_run)
    patch_backend_tests(project, dry_run)
    patch_frontend_tests(project, dry_run)

    if failures:
        print(f"FAILED {project.name}")
        for item in failures:
            print(f"  - {item}")
        return 1
    print(f"OK {project.name}{' (dry run)' if dry_run else ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
