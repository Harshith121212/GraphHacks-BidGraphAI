"""Focused tests for OpenRouter response handling without network or FalkorDB."""

from types import SimpleNamespace

import pytest

from agent.mcp_agent import BidGraphMCPAgent


@pytest.mark.asyncio
async def test_nemotron_returns_visible_answer(monkeypatch):
    calls = []

    async def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(
            choices=[SimpleNamespace(
                message=SimpleNamespace(content="  Useful summary  "),
                finish_reason="stop",
            )]
        )

    agent = BidGraphMCPAgent.__new__(BidGraphMCPAgent)
    agent.client_alpha = SimpleNamespace(chat=SimpleNamespace(
        completions=SimpleNamespace(create=create)
    ))
    agent.client_beta = None
    agent.nemotron_model = "nvidia/nemotron-3.5-super-vl:free"
    agent._llm_cooldown_until = 0
    agent._llm_call_timestamps = []
    agent._LLM_MAX_CALLS_PER_MINUTE = 40

    answer = await agent._alpha_call_model_async("test prompt")
    assert answer == "Useful summary"
    assert calls[0]["max_tokens"] >= 512
    assert calls[0]["extra_body"] == {"reasoning": {"enabled": False}}


@pytest.mark.asyncio
async def test_nemotron_does_not_expose_reasoning_as_answer():
    async def create(**kwargs):
        return SimpleNamespace(
            choices=[SimpleNamespace(
                message=SimpleNamespace(content=None, reasoning="private reasoning"),
                finish_reason="length",
            )]
        )

    agent = BidGraphMCPAgent.__new__(BidGraphMCPAgent)
    agent.client_alpha = SimpleNamespace(chat=SimpleNamespace(
        completions=SimpleNamespace(create=create)
    ))
    agent.client_beta = None
    agent.nemotron_model = "nvidia/nemotron-3.5-super-vl:free"
    agent._llm_cooldown_until = 0
    agent._llm_call_timestamps = []
    agent._LLM_MAX_CALLS_PER_MINUTE = 40

    assert await agent._alpha_call_model_async("test prompt") is None
