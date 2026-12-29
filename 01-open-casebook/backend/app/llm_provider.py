import json

import httpx

from .config import settings


class LLMProvider:
    """Unified LLM provider supporting OpenRouter, Ollama, and deterministic fallback."""

    def __init__(self):
        self.openrouter_api_key = settings.openrouter_api_key
        self.openrouter_url = settings.openrouter_base_url
        self.openrouter_model = settings.openrouter_model
        self.openrouter_enabled = bool(
            settings.openrouter_enabled or settings.openrouter_api_key
        )

        self.ollama_url = settings.ollama_url
        self.ollama_model = settings.ollama_model
        self.ollama_enabled = settings.ollama_enabled
        # A 27B model on an M5 needs ~20s per call; a 4B model needs ~2-7s.
        # Timeouts are configurable so the same code serves both.
        self.ollama_plan_timeout = settings.ollama_plan_timeout
        self.ollama_synthesis_timeout = settings.ollama_synthesis_timeout

    async def plan(self, question: str) -> dict:
        """Analyze query and provide search rewrite and route."""
        prompt = (
            "Analyze this legal research query. Respond with a JSON object with two keys:\n"
            '1. "rewrite": a focused legal search query optimized for case law precedent search.\n'
            '2. "route": one of ["document", "structured", "graph", "mixed", "refuse"].\n\n'
            f"Query: {question}"
        )

        # 1. Try OpenRouter if enabled/configured
        if self.openrouter_enabled and self.openrouter_api_key:
            res = await self._call_openrouter(prompt)
            if res:
                return {**res, "model_mode": f"openrouter:{self.openrouter_model}"}

        # 2. Try Ollama if enabled
        if self.ollama_enabled:
            res = await self._call_ollama(prompt)
            if res:
                return {**res, "model_mode": f"ollama:{self.ollama_model}"}

        # 3. Deterministic template fallback
        return {
            "rewrite": question,
            "route": "mixed",
            "model_mode": "template-only",
        }

    async def synthesize_answer(self, question: str, cases: list[dict]) -> str | None:
        """Synthesize a grounded legal research summary with citations using LLM."""
        if not cases:
            return None

        case_summaries = []
        for i, c in enumerate(cases[:3], 1):
            case_summaries.append(
                f"[{i}] Citation: {c['citation']}\nCourt: {c['court']}\nDate: {c['date']}\nHolding/Reasoning: {c['text']}"
            )
        context = "\n\n".join(case_summaries)

        prompt = (
            "You are a legal research assistant. Provide a concise, objective summary addressing the question based ONLY on the provided Illinois case authorities.\n"
            "Requirements:\n"
            "- Every factual or legal claim must explicitly cite one of the cases by citation or bracket reference.\n"
            "- Explicitly state which court decided the case (e.g., Illinois Supreme Court vs Appellate Court) and whether it is binding.\n"
            "- Do not give legal advice.\n\n"
            f"Question: {question}\n\n"
            f"Authorities:\n{context}\n\n"
            "Answer:"
        )

        if self.openrouter_enabled and self.openrouter_api_key:
            text = await self._call_openrouter_text(prompt)
            if text:
                return text

        if self.ollama_enabled:
            text = await self._call_ollama_text(prompt)
            if text:
                return text

        return None

    async def _call_openrouter(self, prompt: str) -> dict | None:
        headers = {
            "Authorization": f"Bearer {self.openrouter_api_key}",
            "HTTP-Referer": "https://github.com/supportvectors/open-casebook",
            "X-Title": "Open Casebook RAG",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.openrouter_model,
            "messages": [
                {"role": "system", "content": "You are a legal search router. Respond only with valid JSON."},
                {"role": "user", "content": prompt},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.1,
        }
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    f"{self.openrouter_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    content = data["choices"][0]["message"]["content"]
                    parsed = json.loads(content)
                    return {
                        "rewrite": parsed.get("rewrite"),
                        "route": parsed.get("route", "mixed"),
                    }
        except Exception:
            pass
        return None

    async def _call_openrouter_text(self, prompt: str) -> str | None:
        headers = {
            "Authorization": f"Bearer {self.openrouter_api_key}",
            "HTTP-Referer": "https://github.com/supportvectors/open-casebook",
            "X-Title": "Open Casebook RAG",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.openrouter_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
        }
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.post(
                    f"{self.openrouter_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data["choices"][0]["message"]["content"].strip()
        except Exception:
            pass
        return None

    async def _call_ollama(self, prompt: str) -> dict | None:
        try:
            async with httpx.AsyncClient(timeout=self.ollama_plan_timeout) as client:
                resp = await client.post(
                    f"{self.ollama_url}/api/generate",
                    json={
                        "model": self.ollama_model,
                        "prompt": prompt,
                        "stream": False,
                        "format": "json",
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    parsed = json.loads(data.get("response", "{}"))
                    return {
                        "rewrite": parsed.get("rewrite"),
                        "route": parsed.get("route", "mixed"),
                    }
        except Exception:
            pass
        return None

    async def _call_ollama_text(self, prompt: str) -> str | None:
        try:
            async with httpx.AsyncClient(timeout=self.ollama_synthesis_timeout) as client:
                resp = await client.post(
                    f"{self.ollama_url}/api/generate",
                    json={
                        "model": self.ollama_model,
                        "prompt": prompt,
                        "stream": False,
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    return data.get("response", "").strip()
        except Exception:
            pass
        return None
