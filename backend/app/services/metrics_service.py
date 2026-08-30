"""Runtime metrics and short-lived event storage for EnergyOps-AI chat workflows."""

from __future__ import annotations

import json
import time
import uuid
from collections import Counter, deque
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class ChatRequestMetrics:
    """Metrics captured for a completed chat request."""

    request_id: str
    intent: str
    selected_agents: list[str]
    latency_ms: float
    had_errors: bool
    timestamp: float


class RedisMonitoringStore:
    """Use Redis as a short-lived runtime event store for dashboard metrics."""

    def __init__(self, redis_url: str, event_ttl_seconds: int = 86400):
        """Store Redis settings and delay the connection until first use."""
        self.redis_url = redis_url
        self.event_ttl_seconds = event_ttl_seconds
        self._client: Any | None = None
        self._unavailable = False

    def append_event(self, event: ChatRequestMetrics) -> None:
        """Append one dashboard event to the Redis list."""
        client = self._get_client()
        if client is None:
            return
        try:
            key = "energyops-ai:monitoring:chat_events"
            client.lpush(key, json.dumps(asdict(event)))
            client.ltrim(key, 0, 199)
            client.expire(key, self.event_ttl_seconds)
        except Exception:  # noqa: BLE001
            self._unavailable = True

    def read_recent_events(self, limit: int = 20) -> list[dict[str, Any]]:
        """Read recent dashboard events from Redis in newest-first order."""
        client = self._get_client()
        if client is None:
            return []
        try:
            key = "energyops-ai:monitoring:chat_events"
            return [json.loads(item) for item in client.lrange(key, 0, limit - 1)]
        except Exception:  # noqa: BLE001
            self._unavailable = True
            return []

    def _get_client(self) -> Any | None:
        """Create a Redis client lazily and return ``None`` when unavailable."""
        if self._unavailable:
            return None
        if self._client is not None:
            return self._client
        try:
            import redis

            self._client = redis.Redis.from_url(self.redis_url, decode_responses=True)
            self._client.ping()
        except Exception:  # noqa: BLE001
            self._unavailable = True
            return None
        return self._client


class MetricsService:
    """Collect process metrics and optionally mirror recent dashboard events to Redis."""

    def __init__(
        self,
        redis_url: str | None = None,
        monitoring_enabled: bool = True,
        event_ttl_seconds: int = 86400,
    ) -> None:
        """Initialize counters, latency history and optional Redis event storage."""
        self.requests = 0
        self.errors = 0
        self.agent_routes: Counter[str] = Counter()
        self.latencies_ms: deque[float] = deque(maxlen=500)
        self.recent_events: deque[ChatRequestMetrics] = deque(maxlen=50)
        self.redis_store = (
            RedisMonitoringStore(redis_url, event_ttl_seconds)
            if monitoring_enabled and redis_url
            else None
        )

    def record_chat_completion(
        self,
        intent: str,
        selected_agents: list[str],
        latency_ms: float,
        had_errors: bool,
    ) -> ChatRequestMetrics:
        """Record metrics for one completed chat request."""
        event = ChatRequestMetrics(
            request_id=uuid.uuid4().hex,
            intent=intent,
            selected_agents=selected_agents,
            latency_ms=latency_ms,
            had_errors=had_errors,
            timestamp=time.time(),
        )
        self.requests += 1
        self.latencies_ms.append(latency_ms)
        if had_errors:
            self.errors += 1
        for agent in selected_agents:
            self.agent_routes[agent] += 1
        self.recent_events.appendleft(event)
        if self.redis_store:
            self.redis_store.append_event(event)
        return event

    def record_request(self, agents: list[str]) -> None:
        """Backward-compatible counter update for older tests or callers."""
        self.requests += 1
        for agent in agents:
            self.agent_routes[agent] += 1

    def record_error(self) -> None:
        """Backward-compatible error counter update."""
        self.errors += 1

    def snapshot(self) -> dict[str, Any]:
        """Return an API-ready metrics snapshot."""
        redis_events = self.redis_store.read_recent_events(20) if self.redis_store else []
        local_events = [asdict(event) for event in list(self.recent_events)[:20]]
        latency_count = len(self.latencies_ms)
        avg_latency = sum(self.latencies_ms) / latency_count if latency_count else 0.0
        return {
            "requests": self.requests,
            "errors": self.errors,
            "agent_routes": dict(self.agent_routes),
            "avg_latency_ms": round(avg_latency, 2),
            "recent_events": redis_events or local_events,
        }
