"""Tests for the document RAG answer agent."""

from backend.app.agents.rag_agent import RAGAgent
from backend.app.schemas.chat import RetrievedDocument


class FakeRetriever:
    """Minimal retriever double returning deterministic chunks."""

    def search(self, question: str) -> list[RetrievedDocument]:
        """Return a single chunk relevant to the test question."""
        return [
            RetrievedDocument(
                document_id="doc-1",
                filename="procedure_rc51.pdf",
                title="Procedure RC-51",
                page=3,
                section="Paiement",
                chunk_id="chunk-1",
                source="/docs/procedure_rc51.pdf",
                text="RC-51 indique un refus émetteur ou des fonds insuffisants.",
                score=0.91,
            )
        ]


class FakeLLMClient:
    """LLM double recording prompts sent by the RAG agent."""

    available = True

    def __init__(self):
        """Initialize prompt capture fields."""
        self.system_prompt: str | None = None
        self.user_prompt: str | None = None

    def chat(self, system: str, user: str) -> str:
        """Capture the prompt pair and return a grounded answer."""
        self.system_prompt = system
        self.user_prompt = user
        return "RC-51 correspond à un refus émetteur ou fonds insuffisants. [Source 1]"


def test_rag_agent_uses_llm_for_grounded_answer():
    """The RAG agent should pass retrieved chunks to the configured LLM."""
    llm = FakeLLMClient()
    answer, docs, citations = RAGAgent(FakeRetriever(), llm).run("Que signifie RC-51 ?")

    assert "Source 1" in answer
    assert docs[0].filename == "procedure_rc51.pdf"
    assert citations[0].page == 3
    assert llm.system_prompt is not None
    assert "N'invente jamais" in llm.system_prompt
    assert llm.user_prompt is not None
    assert "RC-51 indique" in llm.user_prompt


def test_rag_agent_keeps_deterministic_fallback_without_llm():
    """The RAG agent should still answer when no LLM provider is available."""
    answer, docs, citations = RAGAgent(FakeRetriever()).run("Que signifie RC-51 ?")

    assert "documentation indexée" in answer
    assert docs
    assert citations
