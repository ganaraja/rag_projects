import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "../src/App";

const response = {
  request_id: "test",
  guardrail: { allowed: true },
  answer: "Based on a cited source, the guidance applies.",
  citations: ["WHO IMCI Chart Booklet, 2014, p. 12"],
  modes: [
    {
      mode: "bm25",
      latency_ms: 4,
      cases: [
        {
          chunk_id: "fm-001-guideline",
          citation: "WHO IMCI Chart Booklet, 2014, p. 12",
          authority: "WHO",
          scope: "Global",
          date: "2014-01-01",
          section_type: "guideline",
          text: "A child with fever and a rash must be assessed for danger signs before any treatment decision.",
          source_url: "https://example.org",
          score: 1,
          authority_label: "Authoritative",
        },
      ],
    },
  ],
  trace: { model_mode: "template-only" },
};

beforeEach(() => {
  global.fetch = jest.fn().mockResolvedValue({
    ok: true,
    status: 200,
    json: async () => response,
  } as unknown as Response);
});

afterEach(() => {
  jest.restoreAllMocks();
});

test("starts with an empty question and a disabled search button", () => {
  render(<App />);

  expect(screen.getByLabelText(/research question/i)).toHaveValue("");
  expect(
    screen.getByRole("button", { name: /search guidelines/i }),
  ).toBeDisabled();
});

test("renders the search result and citation", async () => {
  const user = userEvent.setup();
  render(<App />);

  await user.type(
    screen.getByLabelText(/research question/i),
    "child with fever and rash danger signs",
  );
  await user.click(screen.getByRole("button", { name: /search guidelines/i }));

  await waitFor(() => {
    expect(screen.getByText(/Grounded guidance/i)).toBeInTheDocument();
  });
  expect(
    screen.getByText(/WHO IMCI Chart Booklet, 2014, p\. 12/i),
  ).toBeInTheDocument();
  expect(screen.getByText(/Verify source/i)).toBeInTheDocument();
});

test("shows an error if the API request fails", async () => {
  global.fetch = jest.fn().mockRejectedValue(new Error("network down"));
  const user = userEvent.setup();
  render(<App />);

  await user.type(
    screen.getByLabelText(/research question/i),
    "child with fever and rash danger signs",
  );
  await user.click(screen.getByRole("button", { name: /search guidelines/i }));

  expect(await screen.findByRole("alert")).toHaveTextContent("network down");
});

test("shows the template fallback provider by default", async () => {
  const user = userEvent.setup();
  render(<App />);

  await user.type(
    screen.getByLabelText(/research question/i),
    "child with fever and rash danger signs",
  );
  await user.click(screen.getByRole("button", { name: /search guidelines/i }));

  expect(await screen.findByText(/Template fallback/i)).toBeInTheDocument();
});

test("shows the OpenRouter model when it served the answer", async () => {
  global.fetch = jest.fn().mockResolvedValue({
    ok: true,
    status: 200,
    json: async () => ({
      ...response,
      trace: {
        model_mode: "openrouter:google/gemini-2.0-flash-001",
        safety_status: "approved",
      },
    }),
  } as unknown as Response);

  const user = userEvent.setup();
  render(<App />);
  await user.type(
    screen.getByLabelText(/research question/i),
    "child with fever and rash danger signs",
  );
  await user.click(screen.getByRole("button", { name: /search guidelines/i }));

  expect(
    await screen.findByText(/OpenRouter · google\/gemini-2\.0-flash-001/i),
  ).toBeInTheDocument();
});

test("keeps the full Ollama model tag including its colon", async () => {
  global.fetch = jest.fn().mockResolvedValue({
    ok: true,
    status: 200,
    json: async () => ({
      ...response,
      trace: { model_mode: "ollama:qwen3.8:27b", safety_status: "approved" },
    }),
  } as unknown as Response);

  const user = userEvent.setup();
  render(<App />);
  await user.type(
    screen.getByLabelText(/research question/i),
    "child with fever and rash danger signs",
  );
  await user.click(screen.getByRole("button", { name: /search guidelines/i }));

  expect(await screen.findByText(/Ollama · qwen3\.8:27b/i)).toBeInTheDocument();
});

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

function makeCase(
  index: number,
  overrides: Partial<RecordResult> = {},
): RecordResult {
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
    ...overrides,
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
  await user.click(screen.getByRole("button", { name: /search guidelines/i }));
  await screen.findByText(/Grounded guidance/i);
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

  // Only the WHO case mentions a rash, in both columns.
  expect(screen.getAllByText(/WHO IMCI Chart Booklet/i)).toHaveLength(2);
  expect(
    screen.queryByText(/MSF Clinical Guidelines, 2020, Ch\. 2/i),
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

  await user.type(
    screen.getByLabelText(/filter results/i),
    "zzz-no-match",
  );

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
