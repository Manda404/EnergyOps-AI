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
from backend.app.evaluation.rag_evaluator import RAGEvaluationCase, RAGRetrievalEvaluator
from backend.app.rag.vector_store import HybridRAGRetriever


def main() -> None:
    """Load evaluation datasets, run evaluators and write a JSON report."""
    settings = get_settings()
    vector_store = HybridRAGRetriever(
        settings.vector_metadata_path,
        embedding_model=settings.embedding_model,
        semantic_backend="local",
        search_mode="sparse",
        sparse_weight=settings.rag_sparse_weight,
        dense_weight=settings.rag_dense_weight,
        default_top_k=settings.rag_top_k,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "rag": RAGRetrievalEvaluator(vector_store, top_k=settings.rag_top_k).evaluate_cases(
            _load_rag_cases(Path("data/evaluation/rag_eval.csv"))
        ),
        "agents": AgentRoutingEvaluator().evaluate_cases(
            _load_agent_cases(Path("data/evaluation/agent_eval.csv"))
        ),
    }
    output_dir = Path("data/evaluation/reports")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "latest_evaluation.json"
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report["rag"]["metrics"], indent=2))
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
