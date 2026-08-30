"""Tests for provider adapters exposed by the LLM client."""

from types import SimpleNamespace

from pydantic import SecretStr

from backend.app.llm.client import LLMClient


def test_huggingface_provider_exposes_langchain_runnable():
    """Hugging Face should be usable by LangChain/LCEL agents."""
    settings = SimpleNamespace(
        llm_provider="huggingface",
        huggingface_api_key=SecretStr("hf_test"),
        groq_api_key=None,
    )

    model = LLMClient(settings).as_langchain_chat_model()

    assert model is not None
