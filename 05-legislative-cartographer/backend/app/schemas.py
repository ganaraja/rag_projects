from pydantic import BaseModel, Field


class RecordChunk(BaseModel):
    record_id: str
    citation: str
    authority: str
    scope: str
    date: str
    subject_area: list[str]
    section_type: str
    text: str
    source_url: str = ""


class SearchModeResult(BaseModel):
    mode: str
    cases: list[dict]
    latency_ms: int
    # `total` is the number of matches visible in the retrieved window, so it is an
    # upper bound rather than the corpus-wide count. `has_more` is exact.
    total: int = 0
    offset: int = 0
    page_size: int = 0
    has_more: bool = False


class SearchRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    modes: list[str] = ["bm25", "dense", "hybrid", "reranked"]
    scope: str | None = None
    authority_filter: str | None = None
    max_results: int = Field(default=10, ge=1, le=50)
    generate_answer: bool = True
    # Offset paging. `max_results` remains the page size so existing callers keep
    # their current behaviour (offset defaults to 0).
    offset: int = Field(default=0, ge=0, le=10_000)


class GuardrailResult(BaseModel):
    allowed: bool
    reason: str | None = None


class SearchResponse(BaseModel):
    request_id: str
    guardrail: GuardrailResult
    answer: str | None = None
    citations: list[str]
    modes: list[SearchModeResult]
    trace: dict
