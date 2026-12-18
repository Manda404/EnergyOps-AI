"""Tests for LangSmith observability configuration."""

import os
from unittest.mock import MagicMock

import langsmith
import pytest
from langsmith import tracing_context
from pydantic import SecretStr

from backend.app.core.settings import Settings
from backend.app.llm.client import LLMClient
from backend.app.observability.langsmith import LangSmithObservability

TOUCHED_ENV = (
    "LANGSMITH_TRACING",
    "LANGSMITH_API_KEY",
    "LANGSMITH_PROJECT",
    "LANGSMITH_ENDPOINT",
    "LANGSMITH_WORKSPACE_ID",
    "LANGSMITH_HIDE_INPUTS",
    "LANGSMITH_HIDE_OUTPUTS",
    "LANGSMITH_TRACING_SAMPLING_RATE",
    "LANGCHAIN_TRACING_V2",
    "LANGCHAIN_PROJECT",
)


@pytest.fixture(autouse=True)
def restore_env(monkeypatch):
    """configure_environment writes os.environ: restore it so no later test traces for real."""
    for name in TOUCHED_ENV:
        monkeypatch.setenv(name, "placeholder")
        monkeypatch.delenv(name)


def test_langsmith_stays_inert_without_api_key():
    """Without a key tracing is off, and the status says why instead of failing silently."""
    observability = LangSmithObservability(Settings(langsmith_enabled=True, langsmith_api_key=None))

    assert observability.status == "no_api_key"
    assert observability.configure_environment() is False
    assert os.environ["LANGSMITH_TRACING"] == "false"


def test_langsmith_exports_modern_env_and_drops_legacy(monkeypatch):
    """Only LANGSMITH_* names are exported; stale LANGCHAIN_* ones cannot redirect traces."""
    monkeypatch.setenv("LANGCHAIN_PROJECT", "stale-project")
    settings = Settings(
        langsmith_enabled=True,
        langsmith_api_key=SecretStr("test-key"),
        langsmith_project="EnergyOps-AI-tests",
        langsmith_workspace_id="ws-123",
        langsmith_tracing_sampling_rate=0.25,
        langsmith_hide_inputs=True,
    )

    assert LangSmithObservability(settings).configure_environment() is True
    assert os.environ["LANGSMITH_TRACING"] == "true"
    assert os.environ["LANGSMITH_PROJECT"] == "EnergyOps-AI-tests"
    assert os.environ["LANGSMITH_WORKSPACE_ID"] == "ws-123"
    assert os.environ["LANGSMITH_TRACING_SAMPLING_RATE"] == "0.25"
    assert os.environ["LANGSMITH_HIDE_INPUTS"] == "true"
    assert "LANGSMITH_HIDE_OUTPUTS" not in os.environ
    assert "LANGCHAIN_PROJECT" not in os.environ


def test_trace_metadata_is_stable_and_free_of_user_text():
    """Thread key and filterable metadata are present; the raw question is not."""
    settings = Settings(langsmith_tags=["local"], llm_model="claude-test")
    context = LangSmithObservability(settings).build_trace_context(
        conversation_id="conversation-1",
        user_query="Combien d'incidents par station ?",
    )

    config = context.as_runnable_config("energyops-ai-chat")
    assert config["run_name"] == "energyops-ai-chat"
    assert config["tags"] == ["local"]
    metadata = config["metadata"]
    assert metadata["conversation_id"] == "conversation-1"
    assert metadata["llm_model"] == "claude-test"
    assert "app_version" in metadata
    assert all("incidents" not in str(value) for value in metadata.values())


def test_anthropic_http_call_is_traced_as_llm_run(monkeypatch):
    """A raw HTTP model call shows up as an llm run with provider, model and token usage."""
    settings = Settings(
        llm_provider="anthropic",
        llm_model="claude-test",
        anthropic_api_key=SecretStr("sk-secret-xyz"),
    )
    response = MagicMock()
    response.json.return_value = {
        "content": [{"type": "text", "text": "Réponse"}],
        "usage": {"input_tokens": 12, "output_tokens": 5},
    }
    monkeypatch.setattr("backend.app.llm.client.requests.post", lambda *a, **k: response)

    runs = []
    with tracing_context(enabled=True, client=MagicMock(spec=langsmith.Client)):
        text = LLMClient(settings)._chat_anthropic(
            "system prompt", "question", langsmith_extra={"on_end": runs.append}
        )

    assert text == "Réponse"
    (run,) = runs
    assert run.run_type == "llm"
    assert run.metadata["ls_provider"] == "anthropic"
    assert run.metadata["ls_model_name"] == "claude-test"
    assert run.extra["metadata"]["usage_metadata"]["total_tokens"] == 17
    assert run.inputs["messages"][1] == {"role": "user", "content": "question"}
    assert "sk-secret-xyz" not in str(run.inputs)  # the client (and its key) is never serialised
