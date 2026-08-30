"""Documentation retrieval agent for EnergyOps-AI."""

from backend.app.rag.vector_store import HybridRAGRetriever
from backend.app.schemas.chat import Citation, RetrievedDocument


class RAGAgent:
    """Retrieve relevant indexed documents and format grounded citations."""

    def __init__(self, vector_store: HybridRAGRetriever):
        """Store the hybrid RAG retriever dependency."""
        self.vector_store = vector_store

    def run(self, question: str) -> tuple[str, list[RetrievedDocument], list[Citation]]:
        """Search documentation and return an answer, retrieved chunks and citations."""
        docs = self.vector_store.search(question)
        if not docs:
            return (
                "Je n'ai pas trouvé d'information supportée par la documentation indexée.",
                [],
                [],
            )
        citations = [
            Citation(
                document=doc.filename,
                page=doc.page,
                excerpt=doc.text[:220],
                source=doc.source,
            )
            for doc in docs
        ]
        context = "\n".join(f"- {doc.text[:300]}" for doc in docs)
        answer = (
            "D'après la documentation indexée, les éléments pertinents sont:\n"
            f"{context}\n\n"
            "La recommandation opérationnelle est de suivre la procédure citée et de vérifier "
            "les données station/terminal avant escalade."
        )
        return answer, docs, citations
