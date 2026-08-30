"""LangSmith tracing integration for EnergyOps-AI."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from backend.app.core.settings import Settings


@dataclass(frozen=True)
class LangSmithTraceContext:
    """Runnable config values attached to LangChain and LangGraph executions."""

    project_name: str
    tags: list[str]
    metadata: dict[str, Any]

    def as_runnable_config(self, run_name: str) -> dict[str, Any]:
        """Return a LangChain RunnableConfig-compatible dictionary."""
        return {
            "run_name": run_name,
            "tags": self.tags,
            "metadata": self.metadata,
        }


class LangSmithObservability:
    """Configure LangSmith tracing from application settings."""

    def __init__(self, settings: Settings):
        """Store settings and derive whether tracing can be enabled."""
        self.settings = settings

    @property
    def enabled(self) -> bool:
        """Return whether LangSmith tracing should be enabled for this process."""
        api_key = self.settings.langsmith_api_key
        has_key = bool(api_key and api_key.get_secret_value().strip())
        return self.settings.langsmith_enabled and has_key

    def configure_environment(self) -> bool:
        """Set LangSmith environment variables consumed by LangChain integrations."""
        if not self.enabled:
            os.environ.setdefault("LANGSMITH_TRACING", "false")
            os.environ.setdefault("LANGCHAIN_TRACING_V2", "false")
            return False

        api_key = self.settings.langsmith_api_key
        if api_key is None:
            return False

        os.environ["LANGSMITH_TRACING"] = "true"
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGSMITH_API_KEY"] = api_key.get_secret_value()
        os.environ["LANGCHAIN_API_KEY"] = api_key.get_secret_value()
        os.environ["LANGSMITH_PROJECT"] = self.settings.langsmith_project
        os.environ["LANGCHAIN_PROJECT"] = self.settings.langsmith_project
        os.environ["LANGSMITH_ENDPOINT"] = self.settings.langsmith_endpoint
        os.environ["LANGCHAIN_ENDPOINT"] = self.settings.langsmith_endpoint
        return True

    def build_trace_context(
        self,
        conversation_id: str,
        user_query: str,
        extra_metadata: dict[str, Any] | None = None,
    ) -> LangSmithTraceContext:
        """Build trace metadata for one EnergyOps-AI chat request."""
        metadata: dict[str, Any] = {
            "app": self.settings.app_name,
            "environment": self.settings.app_env,
            "conversation_id": conversation_id,
            "question_preview": user_query[:240],
            "llm_provider": self.settings.llm_provider,
            "rag_search_mode": self.settings.rag_search_mode,
            "rag_semantic_backend": self.settings.rag_semantic_backend,
        }
        if extra_metadata:
            metadata.update(extra_metadata)
        return LangSmithTraceContext(
            project_name=self.settings.langsmith_project,
            tags=list(self.settings.langsmith_tags),
            metadata=metadata,
        )


def configure_langsmith(settings: Settings) -> bool:
    """Configure LangSmith tracing once during application startup."""
    return LangSmithObservability(settings).configure_environment()
