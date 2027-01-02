import { FormEvent, useState } from "react";
import "./styles.css";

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

interface ModeResult {
  mode: string;
  cases: RecordResult[];
  latency_ms: number;
  total: number;
  offset: number;
  page_size: number;
  has_more: boolean;
}

interface SearchResponse {
  request_id: string;
  guardrail: { allowed: boolean; reason?: string };
  answer?: string;
  citations: string[];
  modes: ModeResult[];
  trace: Record<string, unknown>;
}

const API = "";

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

function providerLabel(trace: Record<string, unknown>): string {
  const mode = String(trace.model_mode ?? "template-only");
  // Model ids can contain colons (e.g. `qwen3.8:27b`), so strip only the
  // provider prefix rather than splitting on every colon.
  if (mode.startsWith("openrouter:"))
    return `OpenRouter · ${mode.slice("openrouter:".length)}`;
  if (mode.startsWith("ollama:"))
    return `Ollama · ${mode.slice("ollama:".length)}`;
  return "Template fallback";
}

export default function App() {
  const [question, setQuestion] = useState("");
  const [response, setResponse] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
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
      const result = await fetch(`${API}/api/v1/search`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question,
          modes: ["bm25", "dense", "hybrid", "reranked"],
          generate_answer: true,
          max_results: size,
          offset,
        }),
      });
      if (!result.ok) throw new Error(`Search failed (${result.status})`);
      setResponse(await result.json());
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Search failed");
    } finally {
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
    <main className="app-shell">
      <header>
        <div>
          <p className="eyebrow">Signal Retrieval</p>
          <h1>The Pharmacovigilance Monitor</h1>
        </div>
        <span className="status-chip">Offline corpus · Report grounded</span>
      </header>

      <section className="search-panel">
        <form onSubmit={runSearch}>
          <label htmlFor="question">Research question</label>
          <div className="search-row">
            <input
              id="question"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Ask about an adverse event or drug interaction"
            />
            <button
              type="submit"
              disabled={loading || question.trim().length < 3}
            >
              {loading ? "Searching" : "Search reports"}
            </button>
          </div>
        </form>
      </section>

      {error && (
        <p role="alert" className="error-banner">
          {error}
        </p>
      )}

      {response && !response.guardrail.allowed && (
        <section className="guardrail" role="alert">
          <strong>Request blocked</strong>
          <p>{response.guardrail.reason}</p>
        </section>
      )}

      {response?.guardrail.allowed && (
        <>
          <section className="answer-panel">
            <div>
              <p className="eyebrow">Grounded answer</p>
              <p>{response.answer}</p>
            </div>
            <p className="disclaimer">
              Signal aid only. Not a clinical or regulatory determination.
            </p>
          </section>

          <p className="provider-line">
            Answer provider: <strong>{providerLabel(response.trace)}</strong>
            {response.trace.safety_status ? (
              <> · Safety: {String(response.trace.safety_status)}</>
            ) : null}
          </p>

          <section className="results-toolbar">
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
                              item.authority_label === "Regulatory"
                                ? "primary"
                                : "secondary"
                            }
                          >
                            {item.authority_label ?? "Literature"}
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
          </section>
        </>
      )}
    </main>
  );
}
