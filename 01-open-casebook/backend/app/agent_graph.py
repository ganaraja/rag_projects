from typing import TypedDict

from .citations import cited_cases
from .llm_provider import LLMProvider


class AgentState(TypedDict, total=False):
    request_id: str
    question: str
    guardrail_allowed: bool
    plan: dict
    retrieval_modes: list[str]
    page_offset: int
    page_size: int
    generate_answer: bool
    evidence: list[dict]
    answer: str
    citations: list[str]
    answer_evidence: list[str]
    safety_status: str
    cache: str


class OpenCasebookAgent:
    def __init__(self, rag_service):
        self.rag = rag_service
        self.llm = LLMProvider()

    async def guardrail(self, state: AgentState) -> AgentState:
        result = self.rag.guardrail(state["question"])
        state["guardrail_allowed"] = result["allowed"]
        state["plan"] = result
        return state

    async def plan(self, state: AgentState) -> AgentState:
        if not state["guardrail_allowed"]:
            return state
        state["plan"] = await self.llm.plan(state["question"])
        return state

    async def retrieve(self, state: AgentState) -> AgentState:
        if not state["guardrail_allowed"]:
            return state
        query_to_search = state["plan"].get("rewrite") or state["question"]
        modes, result = self.rag.search(
            query_to_search,
            state.get("retrieval_modes", ["bm25", "dense", "hybrid", "reranked"]),
            state.get("page_size", 10),
            state.get("page_offset", 0),
        )
        state["evidence"] = modes
        state["cache"] = result.get("cache", "miss")

        # Try LLM synthesis first if cases exist, otherwise use template composition
        reranked_mode = next((m for m in modes if m["mode"] == "reranked"), None)
        reranked_cases = reranked_mode["cases"] if reranked_mode else []
        if state.get("page_offset", 0):
            reranked_cases = self.rag.corpus.reranked_search(
                query_to_search, state.get("page_size", 10)
            )

        known_citations = result["citations"]
        state["answer"] = result["answer"]
        state["citations"] = known_citations
        state["answer_evidence"] = known_citations
        if state.get("generate_answer", True):
            llm_answer = await self.llm.synthesize_answer(
                state["question"], reranked_cases
            )
            # Compare with markdown/whitespace normalisation: models often write
            # `*Case v. Name*, 2019 IL 123456`, which exact matching would reject.
            if llm_answer and cited_cases(llm_answer, known_citations):
                state["answer"] = llm_answer
        return state

    async def verify(self, state: AgentState) -> AgentState:
        if not state["guardrail_allowed"]:
            state["safety_status"] = "refused"
            state["answer"] = state["plan"].get("reason", "This request was rejected.")
            state["citations"] = []
            return state

        valid_citations = {
            citation
            for mode in state.get("evidence", [])
            for case in mode["cases"]
            for citation in [case["citation"]]
        } | set(state.get("answer_evidence", []))
        citations = [item for item in state.get("citations", []) if item in valid_citations]
        state["citations"] = citations
        state["safety_status"] = "approved" if citations else "review"
        if not citations:
            state["answer"] = "No sufficiently relevant Illinois authority found."
        return state

    async def run(
        self,
        request_id: str,
        question: str,
        modes: list[str],
        offset: int = 0,
        limit: int = 10,
        generate_answer: bool = True,
    ) -> dict:
        state: AgentState = {
            "request_id": request_id,
            "question": question,
            "retrieval_modes": modes,
            "page_offset": offset,
            "page_size": limit,
            "generate_answer": generate_answer,
            "evidence": [],
            "citations": [],
        }

        try:
            from langgraph.graph import END, StateGraph

            builder = StateGraph(AgentState)
            builder.add_node("guardrail", self.guardrail)
            builder.add_node("plan", self.plan)
            builder.add_node("retrieve", self.retrieve)
            builder.add_node("verify", self.verify)
            builder.set_entry_point("guardrail")
            builder.add_edge("guardrail", "plan")
            builder.add_edge("plan", "retrieve")
            builder.add_edge("retrieve", "verify")
            builder.add_edge("verify", END)
            graph = builder.compile()
            return await graph.ainvoke(state)
        except ImportError:
            state = await self.guardrail(state)
            state = await self.plan(state)
            state = await self.retrieve(state)
            return await self.verify(state)
