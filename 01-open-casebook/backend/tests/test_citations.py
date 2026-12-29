from app.citations import cited_cases, contains_citation, normalize_for_matching


def test_normalize_strips_markdown_and_collapses_whitespace():
    assert normalize_for_matching("*Chicago Property Trust v. Bell*,  2019 IL 123456") == (
        "chicago property trust v. bell, 2019 il 123456"
    )


def test_contains_citation_accepts_markdown_emphasis():
    answer = "In *Chicago Property Trust v. Bell*, 2019 IL 123456, the court held..."
    assert contains_citation(answer, "Chicago Property Trust v. Bell, 2019 IL 123456")


def test_contains_citation_accepts_backticks_and_double_spaces():
    answer = "See `Green Apartments v. Ortiz`, 2023 IL App  (1st) 221001 for details."
    assert contains_citation(answer, "Green Apartments v. Ortiz, 2023 IL App (1st) 221001")


def test_contains_citation_rejects_unrelated_case():
    answer = "See Fictional v. Nobody, 999 U.S. 1 (2026)."
    assert not contains_citation(answer, "Chicago Property Trust v. Bell, 2019 IL 123456")


def test_contains_citation_handles_empty_inputs():
    assert not contains_citation("", "Chicago Property Trust v. Bell, 2019 IL 123456")
    assert not contains_citation("some answer", "")


def test_cited_cases_returns_only_referenced_citations():
    citations = [
        "Chicago Property Trust v. Bell, 2019 IL 123456",
        "Green Apartments v. Ortiz, 2023 IL App (1st) 221001",
    ]
    answer = "Under *Chicago Property Trust v. Bell*, 2019 IL 123456, eviction is barred."
    assert cited_cases(answer, citations) == ["Chicago Property Trust v. Bell, 2019 IL 123456"]
