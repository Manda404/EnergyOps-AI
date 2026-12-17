"""RAG retrieval ranking and answer evaluation for EnergyOps-AI.

Ranking metrics are computed on the documents behind the top-k chunks, ranked by first
appearance, so several chunks from one manual count as one retrieved document. A case may
list several relevant documents in `expected_source`, separated by "|".
"""

from __future__ import annotations

import math
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from backend.app.agents.rag_agent import RAGAgent
from backend.app.core.settings import Settings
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
    precision_at_k: float
    recall_at_k: float
    average_precision: float
    ndcg_at_k: float
    context_contains_expected_text: bool
    answer_contains_expected_text: bool


def ranking_metrics(retrieved_sources: list[str], expected_sources: list[str], k: int) -> dict:
    """Score one ranked list of chunk sources against the relevant documents.

    - precision@k: share of the top-k chunks that come from a relevant document;
    - hit@k, reciprocal rank, recall@k, AP@k, nDCG@k: on the deduplicated document ranking.
    """
    expected = [item.strip().lower() for item in expected_sources if item.strip()]
    if not expected:
        raise ValueError("A RAG evaluation case needs at least one expected source.")
    top = [source.lower() for source in retrieved_sources[:k]]

    def matches(source: str) -> str | None:
        return next((item for item in expected if item in source), None)

    chunk_precision = sum(matches(source) is not None for source in top) / k

    ranked_docs = list(dict.fromkeys(top))
    found: list[str] = []
    gains: list[int] = []
    for source in ranked_docs:
        item = matches(source)
        relevant = item is not None and item not in found
        if relevant:
            found.append(item)
        gains.append(int(relevant))

    first_hit = next((rank for rank, gain in enumerate(gains, start=1) if gain), 0)
    hits_so_far = 0
    precision_sum = 0.0
    for rank, gain in enumerate(gains, start=1):
        if gain:
            hits_so_far += 1
            precision_sum += hits_so_far / rank
    dcg = sum(gain / math.log2(rank + 1) for rank, gain in enumerate(gains, start=1))
    ideal = sum(1 / math.log2(rank + 1) for rank in range(1, min(k, len(expected)) + 1))

    return {
        "hit_at_k": first_hit > 0,
        "reciprocal_rank": round(1 / first_hit, 4) if first_hit else 0.0,
        "precision_at_k": round(chunk_precision, 4),
        "recall_at_k": round(len(found) / len(expected), 4),
        "average_precision": round(precision_sum / min(k, len(expected)), 4),
        "ndcg_at_k": round(dcg / ideal, 4),
    }


class RAGRetrievalEvaluator:
    """Evaluate retrieval ranking quality and simple grounded-answer coverage."""

    def __init__(self, vector_store: HybridRAGRetriever, top_k: int = 4):
        """Store the retriever and evaluation cutoff."""
        self.vector_store = vector_store
        self.top_k = top_k
        self.rag_agent = RAGAgent(vector_store)

    def evaluate_cases(self, cases: list[RAGEvaluationCase]) -> dict:
        """Evaluate multiple RAG cases and return aggregate metrics plus details."""
        details = [self.evaluate_case(case) for case in cases]
        count = len(details) or 1

        def mean(field: str) -> float:
            return round(sum(float(getattr(item, field)) for item in details) / count, 4)

        return {
            "metrics": {
                "rag_hit_rate_at_k": mean("hit_at_k"),
                "rag_mrr_at_k": mean("reciprocal_rank"),
                "rag_precision_at_k": mean("precision_at_k"),
                "rag_recall_at_k": mean("recall_at_k"),
                "rag_map_at_k": mean("average_precision"),
                "rag_ndcg_at_k": mean("ndcg_at_k"),
                "context_contains_expected_rate": mean("context_contains_expected_text"),
                "answer_contains_expected_rate": mean("answer_contains_expected_text"),
                "cases": len(details),
                "top_k": self.top_k,
            },
            "details": [asdict(item) for item in details],
        }

    def evaluate_case(self, case: RAGEvaluationCase) -> RAGEvaluationResult:
        """Evaluate one RAG case against retrieved chunks and the generated answer."""
        documents = self.vector_store.search(case.question, top_k=self.top_k)
        answer, _docs, _citations = self.rag_agent.run(case.question)
        retrieved_sources = [doc.filename for doc in documents]
        retrieved_context = "\n".join(doc.text for doc in documents).lower()
        return RAGEvaluationResult(
            question=case.question,
            category=case.category,
            expected_source=case.expected_source,
            retrieved_sources=retrieved_sources,
            **ranking_metrics(retrieved_sources, case.expected_source.split("|"), self.top_k),
            context_contains_expected_text=case.expected_answer.lower() in retrieved_context,
            answer_contains_expected_text=case.expected_answer.lower() in answer.lower(),
        )


def build_evaluation_retriever(
    settings: Settings,
    search_mode: str,
    docs_path: Path | None = None,
) -> HybridRAGRetriever:
    """Index the sample corpus in a throwaway local index, so scores never depend on uploads."""
    workdir = Path(tempfile.mkdtemp(prefix=f"rag-eval-{search_mode}-"))
    retriever = HybridRAGRetriever(
        workdir / "metadata.json",
        embedding_model=settings.embedding_model,
        semantic_backend="local",
        search_mode=search_mode,
        sparse_weight=settings.rag_sparse_weight,
        dense_weight=settings.rag_dense_weight,
        default_top_k=settings.rag_top_k,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )
    for path in sorted((docs_path or settings.sample_docs_path).glob("*")):
        if path.suffix.lower() in {".txt", ".pdf"}:
            retriever.add_file(path)
    if search_mode != "sparse" and not retriever.dense_available:
        # Without this, dense and hybrid silently fall back to BM25 and the comparison lies.
        raise RuntimeError(
            f"Embedding model {settings.embedding_model!r} could not be loaded: "
            "install sentence-transformers or check the model download."
        )
    return retriever
