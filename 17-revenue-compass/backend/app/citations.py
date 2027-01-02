"""Citation matching helpers.

LLMs format citations inconsistently: markdown emphasis (`*Case v. Name*`),
backticks, doubled spaces, or a stray space before a reporter. Exact substring
matching therefore rejects perfectly grounded answers. Normalise both sides
before comparing so the citation gate tests grounding, not formatting.
"""

import re

_MARKDOWN_CHARS = re.compile(r"[*_`]")
_WHITESPACE = re.compile(r"\s+")


def normalize_for_matching(text: str) -> str:
    """Lowercase, strip markdown emphasis and collapse whitespace."""
    cleaned = _MARKDOWN_CHARS.sub("", text)
    cleaned = _WHITESPACE.sub(" ", cleaned)
    return cleaned.strip().lower()


def contains_citation(answer: str, citation: str) -> bool:
    """True when `citation` appears in `answer`, ignoring markdown/whitespace noise."""
    if not answer or not citation:
        return False
    return normalize_for_matching(citation) in normalize_for_matching(answer)


def cited_cases(answer: str, citations: list[str]) -> list[str]:
    """Return the subset of `citations` that the answer actually references."""
    return [citation for citation in citations if contains_citation(answer, citation)]
