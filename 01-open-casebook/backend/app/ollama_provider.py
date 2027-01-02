import httpx

from .config import settings


class OllamaProvider:
    async def plan(self, question: str) -> dict:
        if not settings.ollama_enabled:
            return {"rewrite": question, "route": "mixed", "model_mode": "template-only"}
        prompt = (
            "Return JSON only with keys rewrite and route. route must be one of: "
            "document, structured, graph, mixed, refuse. User: " + question
        )
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(
                    f"{settings.ollama_url}/api/generate",
                    json={
                        "model": settings.ollama_model,
                        "prompt": prompt,
                        "stream": False,
                        "format": "json",
                        "options": {"temperature": 0},
                    },
                )
                response.raise_for_status()
                import json
                data = response.json()
                parsed = json.loads(data.get("response", "{}"))
                return {
                    "rewrite": parsed.get("rewrite", question),
                    "route": parsed.get("route", "mixed"),
                    "model_mode": "ollama",
                }
        except Exception:
            return {"rewrite": question, "route": "mixed", "model_mode": "template-only"}
