"""Agent-routing evaluation for EnergyOps-AI."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from backend.app.agents.router import route_query


@dataclass(frozen=True)
class AgentRoutingEvaluationCase:
    """One reference question with expected specialist agents."""

    question: str
    expected_agents: list[str]
    category: str


@dataclass(frozen=True)
class AgentRoutingEvaluationResult:
    """Routing evaluation result for a single question."""

    question: str
    category: str
    expected_agents: list[str]
    selected_agents: list[str]
    exact_match: bool
    contains_expected_agents: bool


def routing_classification_metrics(details: list[AgentRoutingEvaluationResult]) -> dict:
    """Micro precision/recall/F1 over agent selections, plus the same per agent.

    Routing is multi-label: precision drops when the supervisor calls agents it does not
    need (cost, latency, noisy answers); recall drops when it misses a needed one.
    """

    def scores(tp: int, fp: int, fn: int) -> dict[str, float]:
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        return {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "support": tp + fn,
        }

    agents = sorted({a for d in details for a in [*d.expected_agents, *d.selected_agents]})
    counts = {agent: [0, 0, 0] for agent in agents}
    for item in details:
        expected, selected = set(item.expected_agents), set(item.selected_agents)
        for agent in agents:
            counts[agent][0] += agent in expected and agent in selected
            counts[agent][1] += agent in selected and agent not in expected
            counts[agent][2] += agent in expected and agent not in selected
    micro = scores(*(sum(c[i] for c in counts.values()) for i in range(3)))
    return {
        "agent_micro_precision": micro["precision"],
        "agent_micro_recall": micro["recall"],
        "agent_micro_f1": micro["f1"],
        "per_agent": {agent: scores(*c) for agent, c in counts.items()},
    }


class AgentRoutingEvaluator:
    """Evaluate whether the supervisor selects the expected specialist agents."""

    def evaluate_cases(self, cases: list[AgentRoutingEvaluationCase]) -> dict:
        """Evaluate multiple routing cases and return aggregate metrics plus details."""
        details = [self.evaluate_case(case) for case in cases]
        count = len(details) or 1
        return {
            "metrics": {
                **routing_classification_metrics(details),
                "agent_exact_match_rate": round(
                    sum(item.exact_match for item in details) / count,
                    4,
                ),
                "agent_contains_expected_rate": round(
                    sum(item.contains_expected_agents for item in details) / count,
                    4,
                ),
                "cases": len(details),
            },
            "details": [asdict(item) for item in details],
        }

    def evaluate_case(self, case: AgentRoutingEvaluationCase) -> AgentRoutingEvaluationResult:
        """Evaluate one routing case using the local deterministic fallback."""
        decision = route_query(case.question, llm_router_enabled=False)
        expected = set(case.expected_agents)
        selected = set(decision.selected_agents)
        return AgentRoutingEvaluationResult(
            question=case.question,
            category=case.category,
            expected_agents=case.expected_agents,
            selected_agents=decision.selected_agents,
            exact_match=selected == expected,
            contains_expected_agents=expected.issubset(selected),
        )
