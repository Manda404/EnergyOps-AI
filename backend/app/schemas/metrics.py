"""Pydantic schemas for API and agent routing metrics."""

from pydantic import BaseModel, Field


class MetricsResponse(BaseModel):
    """Snapshot of backend request, error and agent-route counters."""

    requests: int
    errors: int
    agent_routes: dict[str, int]
    avg_latency_ms: float = 0
    resolved: int = 0
    unresolved: int = 0
    resolution_rate: float | None = None
    recent_events: list[dict] = Field(default_factory=list)
