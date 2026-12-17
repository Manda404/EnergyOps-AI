import pytest

from backend.app.evaluation.agent_evaluator import (
    AgentRoutingEvaluationResult,
    routing_classification_metrics,
)
from backend.app.evaluation.rag_evaluator import ranking_metrics


def test_ranking_metrics_match_hand_computed_values():
    # Chunks: a, x, a, b -> documents ranked a(1) x(2) b(3); relevant documents a and b.
    metrics = ranking_metrics(["a.txt", "x.txt", "a.txt", "b.txt"], ["a", "b"], k=4)

    assert metrics["hit_at_k"] is True
    assert metrics["reciprocal_rank"] == 1.0
    assert metrics["precision_at_k"] == 0.75  # 3 of 4 chunks come from a relevant document
    assert metrics["recall_at_k"] == 1.0
    assert metrics["average_precision"] == pytest.approx((1 / 1 + 2 / 3) / 2, abs=1e-4)
    # DCG = 1/log2(2) + 1/log2(4) = 1.5 ; IDCG = 1 + 1/log2(3)
    assert metrics["ndcg_at_k"] == pytest.approx(1.5 / 1.6309, abs=1e-3)


def test_ranking_metrics_score_zero_when_nothing_relevant_is_retrieved():
    metrics = ranking_metrics(["x.txt", "y.txt"], ["a"], k=4)

    assert metrics == {
        "hit_at_k": False,
        "reciprocal_rank": 0.0,
        "precision_at_k": 0.0,
        "recall_at_k": 0.0,
        "average_precision": 0.0,
        "ndcg_at_k": 0.0,
    }


def test_ranking_metrics_rejects_case_without_expected_source():
    with pytest.raises(ValueError):
        ranking_metrics(["a.txt"], [""], k=4)


def test_routing_metrics_penalize_extra_agents_in_precision_only():
    def result(expected, selected):
        return AgentRoutingEvaluationResult("q", "c", expected, selected, False, True)

    metrics = routing_classification_metrics(
        [result(["rag"], ["rag", "sql"]), result(["sql"], ["sql"])]
    )

    assert metrics["agent_micro_precision"] == pytest.approx(2 / 3, abs=1e-4)
    assert metrics["agent_micro_recall"] == 1.0
    assert metrics["agent_micro_f1"] == 0.8
    assert metrics["per_agent"]["sql"]["precision"] == 0.5
