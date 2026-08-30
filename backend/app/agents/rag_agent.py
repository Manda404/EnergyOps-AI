"""Documentation retrieval agent for EnergyOps-AI."""

from backend.app.agents.prompts import RAG_ANSWER_SYSTEM_PROMPT, RAG_ANSWER_USER_PROMPT_TEMPLATE
from backend.app.llm import LLMClient
from backend.app.rag.vector_store import HybridRAGRetriever
from backend.app.schemas.chat import Citation, RetrievedDocument


class RAGAgent:
    """Retrieve relevant indexed documents and format grounded citations."""

    def __init__(self, vector_store: HybridRAGRetriever, llm_client: LLMClient | None = None):
        """Store retrieval and optional LLM dependencies."""
        self.vector_store = vector_store
        self.llm_client = llm_client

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
        context = self._format_context(docs)
        answer = self._answer_with_llm(question, context) or self._fallback_answer(context)
        return answer, docs, citations

    @staticmethod
    def _format_context(docs: list[RetrievedDocument]) -> str:
        """Convert retrieved chunks into a compact source block for the answer prompt."""
        blocks = []
        for index, doc in enumerate(docs, start=1):
            page = f", page={doc.page}" if doc.page is not None else ""
            section = f", section={doc.section}" if doc.section else ""
            blocks.append(
                f"[Source {index}] document={doc.filename}{page}{section}\n"
                f"{doc.text[:1200]}"
            )
        return "\n\n".join(blocks)

    def _answer_with_llm(self, question: str, context: str) -> str | None:
        """Generate a grounded documentary answer when a provider is available."""
        if self.llm_client is None or not self.llm_client.available:
            return None
        user_prompt = RAG_ANSWER_USER_PROMPT_TEMPLATE.format(
            question=question,
            context=context,
        )
        return self.llm_client.chat(RAG_ANSWER_SYSTEM_PROMPT, user_prompt)

    @staticmethod
    def _fallback_answer(context: str) -> str:
        """Return a deterministic answer when the LLM provider is unavailable."""
        return (
            "D'après la documentation indexée, les éléments pertinents sont:\n"
            f"{context}\n\n"
            "La recommandation opérationnelle est de suivre la procédure citée et de vérifier "
            "les données station/terminal avant escalade."
        )
