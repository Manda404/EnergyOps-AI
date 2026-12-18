"""LangSmith tracing integration for EnergyOps-AI."""

from __future__ import annotations

import os
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version
from typing import Any

from langchain_core.tracers.langchain import wait_for_all_tracers

from backend.app.core.settings import Settings
from backend.app.observability.logging import get_logger

logger = get_logger(component="langsmith")

try:
    APP_VERSION = version("energyops-ai")
except PackageNotFoundError:  # running from a source tree without an install
    APP_VERSION = "dev"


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
    def status(self) -> str:
        """`enabled`, `disabled` (turned off in config) or `no_api_key`."""
        if not self.settings.langsmith_enabled:
            return "disabled"
        api_key = self.settings.langsmith_api_key
        if not (api_key and api_key.get_secret_value().strip()):
            return "no_api_key"
        return "enabled"

    @property
    def enabled(self) -> bool:
        """Return whether LangSmith tracing should be enabled for this process."""
        return self.status == "enabled"

    def configure_environment(self) -> bool:
        """Export the LANGSMITH_* variables the SDK and LangChain read, and say what happened."""
        status = self.status
        if status != "enabled":
            os.environ["LANGSMITH_TRACING"] = "false"
            reason = (
                "LANGSMITH_API_KEY is empty" if status == "no_api_key" else "disabled in config"
            )
            logger.warning("LangSmith tracing is OFF", reason=reason)
            return False

        settings = self.settings
        exported = {
            "LANGSMITH_TRACING": "true",
            "LANGSMITH_API_KEY": settings.langsmith_api_key.get_secret_value(),
            "LANGSMITH_PROJECT": settings.langsmith_project,
            "LANGSMITH_ENDPOINT": settings.langsmith_endpoint,
            "LANGSMITH_WORKSPACE_ID": settings.langsmith_workspace_id,
            "LANGSMITH_HIDE_INPUTS": "true" if settings.langsmith_hide_inputs else None,
            "LANGSMITH_HIDE_OUTPUTS": "true" if settings.langsmith_hide_outputs else None,
            "LANGSMITH_TRACING_SAMPLING_RATE": (
                None
                if settings.langsmith_tracing_sampling_rate is None
                else str(settings.langsmith_tracing_sampling_rate)
            ),
        }
        for name, value in exported.items():
            if value is not None:
                os.environ[name] = value
        # The SDK still reads legacy LANGCHAIN_* names: drop them so they cannot redirect traces.
        for name in (
            "LANGCHAIN_TRACING_V2",
            "LANGCHAIN_PROJECT",
            "LANGCHAIN_ENDPOINT",
            "LANGCHAIN_API_KEY",
        ):
            os.environ.pop(name, None)
        logger.info(
            "LangSmith tracing is ON",
            project=settings.langsmith_project,
            endpoint=settings.langsmith_endpoint,
            sampling_rate=settings.langsmith_tracing_sampling_rate or 1.0,
        )
        return True

    def build_trace_context(
        self,
        conversation_id: str,
        user_query: str,
        extra_metadata: dict[str, Any] | None = None,
    ) -> LangSmithTraceContext:
        """Build trace metadata for one EnergyOps-AI chat request.

        `conversation_id` is one of LangSmith's thread keys, so every turn of a conversation lands
        in one thread. Metadata stays small and stable for filters and alerts; the question itself
        is already the root run's input, so it is not copied here.
        """
        del user_query  # kept in the signature for callers; never copied into metadata
        metadata: dict[str, Any] = {
            "app": self.settings.app_name,
            "app_version": APP_VERSION,
            "environment": self.settings.app_env,
            "conversation_id": conversation_id,
            "llm_provider": self.settings.llm_provider,
            "llm_model": self.settings.llm_model,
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


def flush_traces() -> None:
    """Send traces still queued in the background: call before a process or script exits."""
    wait_for_all_tracers()
