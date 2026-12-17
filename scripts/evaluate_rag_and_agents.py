"""Run local RAG and agent-routing evaluations for EnergyOps-AI."""

from __future__ import annotations

import csv
import json
from datetime import UTC, datetime
from pathlib import Path

from backend.app.core.settings import get_settings
from backend.app.evaluation.agent_evaluator import (
    AgentRoutingEvaluationCase,
    AgentRoutingEvaluator,
)
from backend.app.evaluation.rag_evaluator import (
    RAGEvaluationCase,
    RAGRetrievalEvaluator,
    build_evaluation_retriever,
)

SEARCH_MODES = ("sparse", "dense", "hybrid")


def main() -> None:
    """Load evaluation datasets, run evaluators and write a JSON report."""
    settings = get_settings()
    rag_cases = _load_rag_cases(Path("data/evaluation/rag_eval.csv"))
    # Same corpus and questions for each mode, so the table shows what hybrid fusion adds.
    rag_by_mode = {
        mode: RAGRetrievalEvaluator(
            build_evaluation_retriever(settings, mode), top_k=settings.rag_top_k
        ).evaluate_cases(rag_cases)
        for mode in SEARCH_MODES
    }
    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "rag_search_mode": settings.rag_search_mode,
        "rag": rag_by_mode[settings.rag_search_mode],
        "rag_by_mode": {mode: result["metrics"] for mode, result in rag_by_mode.items()},
        "agents": AgentRoutingEvaluator().evaluate_cases(
            _load_agent_cases(Path("data/evaluation/agent_eval.csv"))
        ),
    }
    output_dir = Path("data/evaluation/reports")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "latest_evaluation.json"
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report["rag_by_mode"], indent=2))
    print(json.dumps(report["agents"]["metrics"], indent=2))
    print(f"Wrote {output_path}")


def _load_rag_cases(path: Path) -> list[RAGEvaluationCase]:
    """Load RAG evaluation cases from CSV."""
    with path.open(encoding="utf-8") as handle:
        return [RAGEvaluationCase(**row) for row in csv.DictReader(handle)]


def _load_agent_cases(path: Path) -> list[AgentRoutingEvaluationCase]:
    """Load agent-routing evaluation cases from CSV."""
    with path.open(encoding="utf-8") as handle:
        return [
            AgentRoutingEvaluationCase(
                question=row["question"],
                expected_agents=row["expected_agents"].split("|"),
                category=row["category"],
            )
            for row in csv.DictReader(handle)
        ]


if __name__ == "__main__":
    main()
