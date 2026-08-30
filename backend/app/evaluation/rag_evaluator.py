"""RAG retrieval and answer evaluation for EnergyOps-AI."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from backend.app.agents.rag_agent import RAGAgent
from backend.app.rag.vector_store import HybridRAGRetriever


@dataclass(frozen=True)
class RAGEvaluationCase:
    """One reference question used to evaluate RAG retrieval."""

    question: str
    expected_source: str
    expected_answer: str
    category: str


@dataclass(frozen=True)
class RAGEvaluationResult:
    """Evaluation result for a single RAG question."""

    question: str
    category: str
    expected_source: str
    retrieved_sources: list[str]
    hit_at_k: bool
    reciprocal_rank: float
    context_contains_expected_text: bool
    answer_contains_expected_text: bool


class RAGRetrievalEvaluator:
    """Evaluate retrieval hit rate, MRR and simple grounded-answer coverage."""

    def __init__(self, vector_store: HybridRAGRetriever, top_k: int = 4):
        """Store the retriever and evaluation cutoff."""
        self.vector_store = vector_store
        self.top_k = top_k
        self.rag_agent = RAGAgent(vector_store)

    def evaluate_cases(self, cases: list[RAGEvaluationCase]) -> dict:
        """Evaluate multiple RAG cases and return aggregate metrics plus details."""
        details = [self.evaluate_case(case) for case in cases]
        count = len(details) or 1
        return {
            "metrics": {
                "rag_hit_rate_at_k": round(sum(item.hit_at_k for item in details) / count, 4),
                "rag_mrr_at_k": round(sum(item.reciprocal_rank for item in details) / count, 4),
                "context_contains_expected_rate": round(
                    sum(item.context_contains_expected_text for item in details) / count,
                    4,
                ),
                "answer_contains_expected_rate": round(
                    sum(item.answer_contains_expected_text for item in details) / count,
                    4,
                ),
                "cases": len(details),
                "top_k": self.top_k,
            },
            "details": [asdict(item) for item in details],
        }

    def evaluate_case(self, case: RAGEvaluationCase) -> RAGEvaluationResult:
        """Evaluate one RAG case against retrieved documents and generated answer."""
        answer, documents, _citations = self.rag_agent.run(case.question)
        documents = documents[: self.top_k]
        retrieved_sources = [doc.filename for doc in documents]
        retrieved_context = "\n".join(doc.text for doc in documents).lower()
        expected = case.expected_source.lower()
        rank = 0
        for index, source in enumerate(retrieved_sources, start=1):
            if expected in source.lower():
                rank = index
                break
        return RAGEvaluationResult(
            question=case.question,
            category=case.category,
            expected_source=case.expected_source,
            retrieved_sources=retrieved_sources,
            hit_at_k=rank > 0,
            reciprocal_rank=round(1 / rank, 4) if rank else 0,
            context_contains_expected_text=case.expected_answer.lower() in retrieved_context,
            answer_contains_expected_text=case.expected_answer.lower() in answer.lower(),
        )
