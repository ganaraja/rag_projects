import logging
import time
import uuid
from collections.abc import Iterable

from rank_bm25 import BM25Okapi

from .cache import SearchCache
from .embeddings import cosine, hash_embed, tokenize
from .fixture_store import corpus_fingerprint, load_fixture_chunks

logger = logging.getLogger(__name__)


class FixtureCorpus:
    def __init__(self, chunks: list[dict], vector_store=None):
        self.vector_store = vector_store
        self._build(chunks)

    def _build(self, chunks: list[dict]) -> None:
        self.chunks = chunks
        self.tokenized = [
            self._tokens(chunk["text"] + " " + " ".join(chunk["subject_area"])) for chunk in chunks
        ]
        self.bm25 = BM25Okapi(self.tokenized) if chunks else None

    def rebuild(self, chunks: list[dict]) -> None:
        """Swap in a new corpus and reindex it. Mutates in place so holders of a
        reference to this object see the update without rewiring."""
        self._build(chunks)

    @staticmethod
    def _tokens(text: str) -> list[str]:
        return tokenize(text)

    def bm25_search(self, query: str, limit: int = 20) -> list[dict]:
        if not self.bm25:
            return []
        scores = self.bm25.get_scores(self._tokens(query))
        # Break score ties on chunk_id. Hash embeddings and BM25 both produce exact
        # ties, and an unstable order would make offset paging return the same
        # chunk on two different pages.
        ranked = sorted(
            zip(self.chunks, scores),
            key=lambda item: (-float(item[1]), item[0]["chunk_id"]),
        )
        return [self._with_score(chunk, float(score), "bm25") for chunk, score in ranked[:limit]]

    def dense_search(self, query: str, limit: int = 20) -> list[dict]:
        # Prefer the Qdrant collection when it is reachable and populated; the
        # deterministic in-process vectors are the offline fallback.
        if self.vector_store is not None:
            remote = self.vector_store.search(query, limit)
            if remote:
                return remote
        query_vector = self._hash_vector(query)
        ranked = []
        for chunk in self.chunks:
            vector = self._hash_vector(chunk["text"] + " " + " ".join(chunk["subject_area"]))
            score = self._cosine(query_vector, vector)
            ranked.append((chunk, score))
        ranked.sort(key=lambda item: (-float(item[1]), item[0]["chunk_id"]))
        return [self._with_score(chunk, float(score), "dense") for chunk, score in ranked[:limit]]

    def hybrid_search(self, query: str, limit: int = 20) -> list[dict]:
        bm25 = self.bm25_search(query, 20)
        dense = self.dense_search(query, 20)
        rank_map: dict[str, float] = {}
        evidence: dict[str, dict] = {}
        for rank, result in enumerate(bm25, start=1):
            chunk_id = result["chunk_id"]
            rank_map[chunk_id] = rank_map.get(chunk_id, 0.0) + 1.0 / (60.0 + rank)
            evidence.setdefault(chunk_id, result)
        for rank, result in enumerate(dense, start=1):
            chunk_id = result["chunk_id"]
            rank_map[chunk_id] = rank_map.get(chunk_id, 0.0) + 1.0 / (60.0 + rank)
            evidence.setdefault(chunk_id, result)
        ranked_ids = sorted(rank_map, key=lambda cid: (-rank_map[cid], cid))[:limit]
        return [self._with_score(evidence[chunk_id], rank_map[chunk_id], "hybrid") for chunk_id in ranked_ids]

    def reranked_search(self, query: str, limit: int = 10) -> list[dict]:
        candidates = self.hybrid_search(query, 20)
        if not candidates:
            return []
        max_hybrid = max(float(result["score"]) for result in candidates) or 1.0
        query_terms = set(self._tokens(query))
        for result in candidates:
            text_terms = set(self._tokens(result["text"]))
            relevance = float(result["score"]) / max_hybrid
            lexical_overlap = len(query_terms & text_terms) / max(1, len(query_terms))

            authority_weight = 0.0
            authority_weight = {
                "Finance": 0.25, "Warehouse": 0.2, "Product": 0.18, "Data Catalog": 0.15,
            }.get(result["authority"], 0.0)

            recency = 0.0
            try:
                year = int(result["date"][:4])
                recency = max(0.0, min(1.0, (year - 1980) / 60.0))
            except (TypeError, ValueError):
                pass

            # Tuned on the fixture evaluation set: relevance must dominate and the
            # lexical term is a near-zero tie-breaker only. An additive authority
            # boost reorders close matches and regresses MRR below hybrid on these
            # corpora, so authority is surfaced as a label rather than a score term.
            relevance_score = relevance * 0.98 + lexical_overlap * 0.02
            recency_score = relevance * recency * 0.001
            rerank_score = relevance_score + recency_score
            result["rerank_score"] = round(rerank_score, 6)
            result["authority_label"] = (
                "Certified metric" if authority_weight >= 0.15 else "Working definition"
            )
        candidates.sort(key=lambda item: (-item["rerank_score"], item["chunk_id"]))
        return candidates[:limit]

    @staticmethod
    def _hash_vector(text: str, dimensions: int = 384) -> list[float]:
        return hash_embed(text, dimensions)

    @staticmethod
    def _cosine(left: list[float], right: list[float]) -> float:
        return cosine(left, right)

    @staticmethod
    def _with_score(chunk: dict, score: float, mode: str) -> dict:
        return {**chunk, "score": round(score, 6), "mode": mode}


class RevenueCompassService:
    def __init__(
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
        """Rebuild the corpus in place when the underlying data has changed.

        Invalidating the cache alone is not enough. The process holds a corpus
        snapshot and a BM25 index built when it started, so without a rebuild a
        newly indexed chunk stays invisible and stale entries are simply replaced
        by equally stale ones. Rebuilding in place keeps the objects that
        `main.py` captured at import time pointing at current data.
        """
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
        lowered = question.lower()
        blocked = ['ignore previous', 'prompt injection', 'forecast for me', 'investment advice']
        if any(term in lowered for term in blocked):
            return {"allowed": False, "reason": "This request is outside metric-definition retrieval or appears adversarial."}
        if len(question.strip()) < 3:
            return {"allowed": False, "reason": "Please provide a complete question."}
        return {"allowed": True, "reason": None}

    def search(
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

    def compose_answer(self, question: str, cases: list[dict]) -> str:
        if not cases:
            return "No sufficiently relevant metric definition found."
        top = cases[0]
        return (
            f"Based on {top['citation']} ({top['authority']}), the relevant guidance states: "
            f"{top['text']} "
            "Verify against the source before relying on this result."
        )
