import json

import httpx
import pytest
from app.llm_provider import LLMProvider

# Captured before any monkeypatching so the factory can still build real clients.
REAL_ASYNC_CLIENT = httpx.AsyncClient


def _patch_transport(monkeypatch, handler):
    """Route every httpx.AsyncClient created by the provider through a mock transport."""

    def factory(*args, **kwargs):
        kwargs.pop("transport", None)
        return REAL_ASYNC_CLIENT(*args, transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr("app.llm_provider.httpx.AsyncClient", factory)


@pytest.fixture
def provider(monkeypatch):
    monkeypatch.setenv("REVENUE_COMPASS_OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("REVENUE_COMPASS_OPENROUTER_MODEL", "test/model")
    monkeypatch.setenv("REVENUE_COMPASS_OLLAMA_ENABLED", "false")

    from app.config import Settings

    fresh = Settings()
    p = LLMProvider()
    p.openrouter_api_key = fresh.openrouter_api_key
    p.openrouter_url = fresh.openrouter_base_url
    p.openrouter_model = fresh.openrouter_model
    p.openrouter_enabled = True
    p.ollama_enabled = False
    return p


@pytest.mark.asyncio
async def test_plan_uses_openrouter_and_returns_model_mode(provider, monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == "Bearer test-key"
        assert request.headers["x-title"] == "The Revenue Compass RAG"
        body = json.loads(request.content)
        assert body["response_format"] == {"type": "json_object"}
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {"rewrite": "gross revenue churn definition cancellations downgrades", "route": "document"}
                            )
                        }
                    }
                ]
            },
        )

    _patch_transport(monkeypatch, handler)

    plan = await provider.plan("gross revenue churn definition cancellations downgrades")
    assert plan["rewrite"] == "gross revenue churn definition cancellations downgrades"
    assert plan["route"] == "document"
    assert plan["model_mode"] == "openrouter:test/model"


@pytest.mark.asyncio
async def test_plan_falls_back_to_template_on_error(provider, monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "upstream"})

    _patch_transport(monkeypatch, handler)

    plan = await provider.plan("gross revenue churn definition cancellations downgrades")
    assert plan == {"rewrite": "gross revenue churn definition cancellations downgrades", "route": "mixed", "model_mode": "template-only"}


@pytest.mark.asyncio
async def test_plan_falls_back_on_malformed_json(provider, monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": "not-json"}}]})

    _patch_transport(monkeypatch, handler)

    plan = await provider.plan("gross revenue churn definition cancellations downgrades")
    assert plan["model_mode"] == "template-only"
    assert plan["rewrite"] == "gross revenue churn definition cancellations downgrades"


@pytest.mark.asyncio
async def test_synthesize_answer_returns_none_without_cases(provider):
    assert await provider.synthesize_answer("question", []) is None


@pytest.mark.asyncio
async def test_synthesize_answer_returns_llm_text(provider, monkeypatch):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "See Source A for the rule."}}]},
        )

    _patch_transport(monkeypatch, handler)

    cases = [
        {
            "citation": "Source A, 2024",
            "authority": "Finance",
            "date": "2024-01-01",
            "text": "The guidance applies.",
        }
    ]
    answer = await provider.synthesize_answer("does the guidance apply", cases)
    assert answer == "See Source A for the rule."
