"""Tests for LangSmith observability configuration."""

import os

from pydantic import SecretStr

from backend.app.core.settings import Settings
from backend.app.observability.langsmith import LangSmithObservability


def test_langsmith_stays_inert_without_api_key(monkeypatch):
    """LangSmith tracing should not activate without credentials."""
    monkeypatch.delenv("LANGSMITH_TRACING", raising=False)
    settings = Settings(langsmith_enabled=True, langsmith_api_key=None)
    observability = LangSmithObservability(settings)

    assert not observability.enabled
    assert observability.configure_environment() is False
    assert os.environ["LANGSMITH_TRACING"] == "false"


def test_langsmith_sets_langchain_environment(monkeypatch):
    """LangSmith tracing should set modern and legacy LangChain env vars."""
    monkeypatch.delenv("LANGSMITH_TRACING", raising=False)
    monkeypatch.delenv("LANGCHAIN_TRACING_V2", raising=False)
    settings = Settings(
        langsmith_enabled=True,
        langsmith_api_key=SecretStr("test-key"),
        langsmith_project="EnergyOps-AI-tests",
        langsmith_tags=["pytest", "energyops-ai"],
    )
    observability = LangSmithObservability(settings)

    assert observability.enabled
    assert observability.configure_environment() is True
    assert os.environ["LANGSMITH_TRACING"] == "true"
    assert os.environ["LANGCHAIN_TRACING_V2"] == "true"
    assert os.environ["LANGSMITH_PROJECT"] == "EnergyOps-AI-tests"


def test_langsmith_trace_context_contains_energyops_metadata():
    """Trace metadata should help filter EnergyOps-AI runs in LangSmith."""
    settings = Settings(langsmith_tags=["local"])
    context = LangSmithObservability(settings).build_trace_context(
        conversation_id="conversation-1",
        user_query="Combien d'incidents par station ?",
    )

    runnable_config = context.as_runnable_config("energyops-ai-chat")
    assert runnable_config["run_name"] == "energyops-ai-chat"
    assert runnable_config["tags"] == ["local"]
    assert runnable_config["metadata"]["conversation_id"] == "conversation-1"
    assert runnable_config["metadata"]["app"] == "EnergyOps-AI"
