"""Deterministic embeddings used when the ML model is not installed.

The index pipeline and the query path MUST use the same embedding function or
vector similarity is meaningless. Both import from here so they cannot drift.
Swap `hash_embed` for `sentence-transformers` (`BAAI/bge-small-en-v1.5`) when the
optional `ml` extra is installed; the 384 dimensions match either way.
"""

import hashlib
import math
import re

DIMENSIONS = 384

_TOKEN_PATTERN = re.compile(r"[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*")


def tokenize(text: str) -> list[str]:
    return _TOKEN_PATTERN.findall(text.lower())


def hash_embed(text: str, dimensions: int = DIMENSIONS) -> list[float]:
    """Bag-of-tokens random projection with L2 normalisation."""
    vector = [0.0] * dimensions
    for token in tokenize(text):
        digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
        index = int.from_bytes(digest[:4], "little") % dimensions
        vector[index] += 1.0 if digest[4] % 2 else -1.0
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def cosine(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right))
