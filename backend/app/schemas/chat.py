"""Pydantic request and response schemas for chat interactions."""

from typing import Any, Literal

from pydantic import BaseModel, Field

AgentName = Literal["rag", "sql", "analysis", "web"]


class Citation(BaseModel):
    """Source citation returned by the RAG agent."""

    document: str
    page: int | None = None
    excerpt: str
    source: str | None = None


class RetrievedDocument(BaseModel):
    """Document chunk retrieved from Elasticsearch or the local fallback retriever."""

    document_id: str
    filename: str
    title: str | None = None
    page: int | None = None
    section: str | None = None
    chunk_id: str
    source: str | None = None
    text: str
    score: float | None = None


class ChatRequest(BaseModel):
    """Payload accepted by the chat endpoint."""

    message: str = Field(min_length=2, max_length=4000)
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    """Full multi-agent response returned to the frontend."""

    conversation_id: str
    intent: str
    selected_agents: list[AgentName]
    answer: str
    citations: list[Citation] = []
    retrieved_documents: list[RetrievedDocument] = []
    sql_query: str | None = None
    sql_results: list[dict[str, Any]] = []
    analysis_results: dict[str, Any] | None = None
    web_results: dict[str, Any] | None = None
    errors: list[str] = []
    latency_ms: float


class FeedbackRequest(BaseModel):
    """User feedback attached to a conversation message."""

    conversation_id: str
    message_id: str | None = None
    rating: Literal["positive", "negative"]
    comment: str | None = None
