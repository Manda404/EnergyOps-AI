"""Pydantic schemas for API and agent routing metrics."""

from pydantic import BaseModel, Field


class MetricsResponse(BaseModel):
    """Snapshot of backend request, error and agent-route counters."""

    requests: int
    errors: int
    agent_routes: dict[str, int]
    avg_latency_ms: float = 0
    recent_events: list[dict] = Field(default_factory=list)
