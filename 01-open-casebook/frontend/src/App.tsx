import { FormEvent, useState } from "react";
import "./styles.css";

interface CaseResult {
  chunk_id: string;
  citation: string;
  court: string;
  jurisdiction: string;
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
  cases: CaseResult[];
  latency_ms: number;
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

  async function runSearch(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setResponse(null);
    try {
      const result = await fetch(`${API}/api/v1/search`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question,
          modes: ["bm25", "dense", "hybrid", "reranked"],
          generate_answer: true,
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

  return (
    <main className="app-shell">
      <header>
        <div>
          <p className="eyebrow">Retrieval Laboratory</p>
          <h1>Open Casebook</h1>
        </div>
        <span className="status-chip">Fixture corpus · Offline ready</span>
      </header>

      <section className="search-panel">
        <form onSubmit={runSearch}>
          <label htmlFor="question">Legal research question</label>
          <div className="search-row">
            <input
              id="question"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Ask about Illinois precedent"
            />
            <button
              type="submit"
              disabled={loading || question.trim().length < 3}
            >
              {loading ? "Searching" : "Search cases"}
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
              Research aid only. Verify current law and jurisdiction.
            </p>
          </section>

          <p className="provider-line">
            Answer provider: <strong>{providerLabel(response.trace)}</strong>
            {response.trace.safety_status ? (
              <> · Safety: {String(response.trace.safety_status)}</>
            ) : null}
          </p>

          <section className="comparison-grid">
            {response.modes.map((mode) => (
              <article className="mode-column" key={mode.mode}>
                <div className="mode-header">
                  <h2>{mode.mode}</h2>
                  <span>{mode.latency_ms} ms</span>
                </div>
                {mode.cases.slice(0, 5).map((item, index) => (
                  <article className="case-card" key={item.chunk_id}>
                    <div className="case-meta">
                      <span>#{index + 1}</span>
                      <span
                        className={
                          item.authority_label === "Binding"
                            ? "binding"
                            : "persuasive"
                        }
                      >
                        {item.authority_label ??
                          (item.jurisdiction === "Illinois"
                            ? "Binding"
                            : "Persuasive")}
                      </span>
                    </div>
                    <h3>{item.citation}</h3>
                    <p className="court">
                      {item.court} · {item.date}
                    </p>
                    <p>{item.text}</p>
                    <a href={item.source_url} target="_blank" rel="noreferrer">
                      Verify source
                    </a>
                  </article>
                ))}
              </article>
            ))}
          </section>
        </>
      )}
    </main>
  );
}
