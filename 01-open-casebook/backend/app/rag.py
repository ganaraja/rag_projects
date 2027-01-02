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
        self._build(chunks)

    @staticmethod
    def _tokens(text: str) -> list[str]:
        return tokenize(text)

    def bm25_search(self, query: str, limit: int = 20) -> list[dict]:
        if not self.bm25:
            return []
        scores = self.bm25.get_scores(self._tokens(query))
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
        ranked_ids = sorted(rank_map, key=lambda chunk_id: (-rank_map[chunk_id], chunk_id))[:limit]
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
            if result["court"] == "Illinois Supreme Court":
                authority_weight = 0.25
            elif result["court"] == "Illinois Appellate Court":
                authority_weight = 0.20
            elif result["court"] == "Seventh Circuit":
                authority_weight = 0.12
            elif result["jurisdiction"].lower() == "illinois":
                authority_weight = 0.10

            recency = 0.0
            try:
                year = int(result["date"][:4])
                recency = max(0.0, min(1.0, (year - 1980) / 60.0))
            except (TypeError, ValueError):
                pass

            # Tuned on the fixture evaluation set: relevance must dominate, and the
            # authority boost is scaled by relevance so a weak match cannot be
            # promoted over a strong one purely because of its court. Recency is a
            # near-zero tie-breaker only -- it must never reorder close matches.
            relevance_score = relevance * 0.90 + lexical_overlap * 0.10
            authority_score = relevance * authority_weight * 0.20
            recency_score = relevance * recency * 0.001
            rerank_score = relevance_score + authority_score + recency_score
            result["rerank_score"] = round(rerank_score, 6)
            result["authority_label"] = "Binding" if authority_weight >= 0.10 else "Persuasive"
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


class OpenCasebookService:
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
        self._fingerprint_fn = fingerprint_fn
        self._reload_fn = reload_fn
        self._fingerprint = fingerprint_fn()

    def _refresh_corpus(self) -> str | None:
        current = self._fingerprint_fn()
        if current is None:
            return None
        if current == self._fingerprint:
            return current
        try:
            chunks = self._reload_fn()
        except Exception as exc:
            logger.warning("Corpus reload failed, keeping current snapshot: %s", exc)
            return None
        self.corpus.rebuild(chunks)
        self.cache.invalidate()
        self._fingerprint = current
        logger.info("Corpus reloaded: %d chunks", len(chunks))
        return current

    def guardrail(self, question: str) -> dict:
        lowered = question.lower()
        blocked = ["ignore previous", "prompt injection", "poem", "weather", "investment advice"]
        if any(term in lowered for term in blocked):
            return {"allowed": False, "reason": "This request is outside legal precedent retrieval or appears adversarial."}
        if len(question.strip()) < 3:
            return {"allowed": False, "reason": "Please provide a complete legal research question."}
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
        fingerprint = self._refresh_corpus()
        cache_key = (
            (fingerprint, tuple(modes), question, offset, limit)
            if fingerprint is not None
            else None
        )
        if cache_key is not None:
            cached = self.cache.get(cache_key)
            if cached is not None:
                mode_results, answer, citations = cached
                trace = {
                    "request_id": str(uuid.uuid4()),
                    "total_latency_ms": round((time.perf_counter() - started) * 1000),
                    "retrieval_modes": list(modes),
                    "model_mode": "template-only",
                    "cache": "hit",
                }
                return mode_results, {
                    **trace,
                    "answer": answer,
                    "citations": citations,
                }

        mode_results = []
        window = offset + limit + 1
        for mode in modes:
            mode_start = time.perf_counter()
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

        reranked = next((m["cases"] for m in mode_results if m["mode"] == "reranked"), None)
        if reranked is None or offset:
            reranked = self.corpus.reranked_search(question, limit)
        answer = self.compose_answer(question, reranked)
        citations = [item["citation"] for item in reranked[:3]]
        if cache_key is not None:
            self.cache.put(
                cache_key,
                ([dict(result) for result in mode_results], answer, tuple(citations)),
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
            return "No sufficiently relevant Illinois authority found."
        if not any(case["jurisdiction"].lower() in {"illinois", "federal"} for case in cases):
            return "No sufficiently relevant Illinois authority found."
        top = cases[0]
        return (
            f"A possible starting point is {top['citation']} from the {top['court']}. "
            f"The available holding states: {top['text']} "
            "Verify the current law and controlling jurisdiction before relying on this result."
        )
