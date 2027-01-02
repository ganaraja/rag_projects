import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import App from "../src/App";

const response = {
  request_id: "test",
  guardrail: { allowed: true },
  answer: "A possible starting point is a cited Illinois case.",
  citations: ["Park v. Chicago Housing, 2018 IL App (1st) 171234"],
  modes: [
    {
      mode: "bm25",
      latency_ms: 4,
      total: 1,
      offset: 0,
      page_size: 10,
      has_more: false,
      cases: [
        {
          chunk_id: "ill-heat-002-holding",
          citation: "Park v. Chicago Housing, 2018 IL App (1st) 171234",
          court: "Illinois Appellate Court",
          jurisdiction: "Illinois",
          date: "2018-11-08",
          section_type: "holding",
          text: "Broken heating may establish a material breach.",
          source_url: "https://case.law",
          score: 1,
          authority_label: "Binding",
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

  expect(screen.getByLabelText(/legal research question/i)).toHaveValue("");
  expect(screen.getByRole("button", { name: /search cases/i })).toBeDisabled();
});

test("renders the search result and citation", async () => {
  const user = userEvent.setup();
  render(<App />);

  await user.type(
    screen.getByLabelText(/legal research question/i),
    "broken heating in Chicago",
  );
  await user.click(screen.getByRole("button", { name: /search cases/i }));

  await waitFor(() => {
    expect(screen.getByText(/Grounded answer/i)).toBeInTheDocument();
  });
  expect(screen.getByText(/Park v\. Chicago Housing/i)).toBeInTheDocument();
  expect(screen.getByText(/Verify source/i)).toBeInTheDocument();
});

test("shows an error if the API request fails", async () => {
  global.fetch = jest.fn().mockRejectedValue(new Error("network down"));
  const user = userEvent.setup();
  render(<App />);

  await user.type(
    screen.getByLabelText(/legal research question/i),
    "broken heating in Chicago",
  );
  await user.click(screen.getByRole("button", { name: /search cases/i }));

  expect(await screen.findByRole("alert")).toHaveTextContent("network down");
});

test("shows the template fallback provider by default", async () => {
  const user = userEvent.setup();
  render(<App />);

  await user.type(
    screen.getByLabelText(/legal research question/i),
    "broken heating in Chicago",
  );
  await user.click(screen.getByRole("button", { name: /search cases/i }));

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
    screen.getByLabelText(/legal research question/i),
    "broken heating in Chicago",
  );
  await user.click(screen.getByRole("button", { name: /search cases/i }));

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
    screen.getByLabelText(/legal research question/i),
    "broken heating in Chicago",
  );
  await user.click(screen.getByRole("button", { name: /search cases/i }));

  expect(await screen.findByText(/Ollama · qwen3\.8:27b/i)).toBeInTheDocument();
});

test("shows a pager only when the backend reports another page", async () => {
  const user = userEvent.setup();
  render(<App />);
  await user.type(
    screen.getByLabelText(/legal research question/i),
    "broken heating in Chicago",
  );
  await user.click(screen.getByRole("button", { name: /search cases/i }));
  await screen.findByText(/Grounded answer/i);

  expect(screen.queryByRole("navigation", { name: /bm25 pages/i })).toBeNull();

  const pagedResponse = {
    ...response,
    modes: response.modes.map((mode) => ({
      ...mode,
      has_more: true,
      page_size: 5,
    })),
  };
  global.fetch = jest.fn().mockResolvedValue({
    ok: true,
    status: 200,
    json: async () => pagedResponse,
  } as unknown as Response);

  await user.selectOptions(screen.getByLabelText(/results per column/i), "5");
  expect(
    await screen.findByRole("navigation", { name: /bm25 pages/i }),
  ).toBeInTheDocument();
  const fetchMock = global.fetch as jest.Mock;
  expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toMatchObject({
    max_results: 5,
    offset: 0,
  });
});

test("loads only the selected mode when paging and preserves the answer", async () => {
  const user = userEvent.setup();
  const firstPage = {
    ...response,
    modes: response.modes.map((mode) => ({
      ...mode,
      has_more: true,
      page_size: 5,
    })),
  };
  const secondPage = {
    ...firstPage,
    answer: "Answer must not replace the original answer.",
    modes: firstPage.modes.map((mode) => ({
      ...mode,
      offset: 10,
      has_more: false,
      cases: [{
        ...mode.cases[0],
        chunk_id: "second-page-case",
        citation: "Second Page Case Citation",
      }],
    })),
  };
  global.fetch = jest
    .fn()
    .mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => firstPage,
    } as unknown as Response)
    .mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => secondPage,
    } as unknown as Response);

  render(<App />);
  await user.type(
    screen.getByLabelText(/legal research question/i),
    "broken heating in Chicago",
  );
  await user.click(screen.getByRole("button", { name: /search cases/i }));
  await screen.findByText(/Grounded answer/i);
  await user.click(screen.getByRole("button", { name: "Next" }));

  await screen.findByText("Second Page Case Citation");
  const fetchMock = global.fetch as jest.Mock;
  const request = JSON.parse(fetchMock.mock.calls[1][1].body);
  expect(request.modes).toEqual(["bm25"]);
  expect(request.offset).toBe(10);
  expect(request.generate_answer).toBe(false);
  expect(screen.getByText(response.answer!)).toBeInTheDocument();
});

test("filters the current page and shows an explicit empty state", async () => {
  const user = userEvent.setup();
  render(<App />);
  await user.type(
    screen.getByLabelText(/legal research question/i),
    "broken heating in Chicago",
  );
  await user.click(screen.getByRole("button", { name: /search cases/i }));
  await screen.findByText(/Grounded answer/i);

  await user.type(screen.getByLabelText(/filter results/i), "unmatched phrase");
  expect(
    await screen.findByText(/No result on this page matches the filter/i),
  ).toBeInTheDocument();
  expect(screen.getByText(/1 result hidden by the filter/i)).toBeInTheDocument();
});
