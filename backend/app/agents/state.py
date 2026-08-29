from typing import Any, TypedDict

from backend.app.schemas.chat import Citation, RetrievedDocument


class AgentState(TypedDict, total=False):
    user_query: str
    conversation_id: str
    intent: str
    selected_agents: list[str]
    retrieved_documents: list[RetrievedDocument]
    rag_answer: str | None
    sql_query: str | None
    sql_results: list[dict[str, Any]]
    analysis_results: dict[str, Any] | None
    citations: list[Citation]
    final_answer: str | None
    errors: list[str]
