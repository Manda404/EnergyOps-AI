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


class AgentRoutingEvaluator:
    """Evaluate whether the supervisor selects the expected specialist agents."""

    def evaluate_cases(self, cases: list[AgentRoutingEvaluationCase]) -> dict:
        """Evaluate multiple routing cases and return aggregate metrics plus details."""
        details = [self.evaluate_case(case) for case in cases]
        count = len(details) or 1
        return {
            "metrics": {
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
