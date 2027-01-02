from app.citations import cited_cases, contains_citation, normalize_for_matching


def test_normalize_strips_markdown_and_collapses_whitespace():
    assert normalize_for_matching("*Source A*,  2024") == "source a, 2024"


def test_contains_citation_accepts_markdown_emphasis():
    answer = "In *Source A*, 2024, the guidance applies."
    assert contains_citation(answer, "Source A, 2024")


def test_contains_citation_accepts_backticks_and_double_spaces():
    answer = "See `Source B`, 2023  for details."
    assert contains_citation(answer, "Source B, 2023")


def test_contains_citation_rejects_unrelated_case():
    answer = "See Fictional v. Nobody, 999 U.S. 1 (2026)."
    assert not contains_citation(answer, "Source A, 2024")


def test_contains_citation_handles_empty_inputs():
    assert not contains_citation("", "Source A, 2024")
    assert not contains_citation("some answer", "")


def test_cited_cases_returns_only_referenced_citations():
    citations = ["Source A, 2024", "Source B, 2023"]
    answer = "Under *Source A*, 2024, the guidance applies."
    assert cited_cases(answer, citations) == ["Source A, 2024"]
