"""Tests for EnergyOps-AI monitoring metrics."""

from backend.app.services.metrics_service import MetricsService


def test_records_chat_completion_metrics():
    """MetricsService should track routes, errors, latency and recent events."""
    service = MetricsService(monitoring_enabled=False)

    service.record_chat_completion(
        intent="multi_agent",
        selected_agents=["sql", "analysis"],
        latency_ms=125.5,
        had_errors=False,
    )

    snapshot = service.snapshot()
    assert snapshot["requests"] == 1
    assert snapshot["errors"] == 0
    assert snapshot["agent_routes"] == {"sql": 1, "analysis": 1}
    assert snapshot["avg_latency_ms"] == 125.5
    assert snapshot["recent_events"][0]["intent"] == "multi_agent"


def test_feedback_stats_keep_the_last_rating_per_answer():
    """US-07: an answer re-rated from unresolved to resolved counts once, as resolved."""
    from backend.app.services.conversation_service import ConversationService

    service = ConversationService.__new__(ConversationService)
    service._client, service._memory = None, {}
    service.add_feedback("c1", {"message_id": "2", "rating": "negative"})
    service.add_feedback("c1", {"message_id": "2", "rating": "positive"})
    service.add_feedback("c1", {"message_id": "4", "rating": "negative"})
    service.add_feedback("c2", {"message_id": "2", "rating": "positive"})

    assert service.feedback_stats() == {"resolved": 2, "unresolved": 1}
