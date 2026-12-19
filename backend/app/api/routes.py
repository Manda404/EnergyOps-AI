"""HTTP routes exposed by the EnergyOps-AI backend."""

import asyncio
import importlib.util
import json
import shutil
import time
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.engine import Engine

from backend.app.agents.graph import EnergyOpsGraph
from backend.app.agents.stream import normalize_events
from backend.app.api.dependencies import (
    get_cached_engine,
    get_conversation_service,
    get_metrics_service,
    get_vector_store,
)
from backend.app.core.settings import Settings, get_settings
from backend.app.database.session import ping_database
from backend.app.observability.langsmith import LangSmithObservability
from backend.app.observability.logging import get_logger
from backend.app.rag.vector_store import HybridRAGRetriever
from backend.app.schemas.chat import ChatRequest, ChatResponse, FeedbackRequest
from backend.app.schemas.documents import DocumentInfo
from backend.app.schemas.metrics import MetricsResponse
from backend.app.services.conversation_service import ConversationService
from backend.app.services.metrics_service import MetricsService

router = APIRouter()
logger = get_logger(component="routes")


@router.get("/health")
def health(
    engine: Engine = Depends(get_cached_engine),
    vector_store: HybridRAGRetriever = Depends(get_vector_store),
) -> dict:
    """Return API, PostgreSQL, Elasticsearch and LangGraph health status."""
    database = "ok"
    try:
        ping_database(engine)
    except Exception:  # noqa: BLE001
        database = "unavailable"
    index = vector_store.elasticsearch_index
    if index is None:
        elasticsearch = "disabled"
    else:
        elasticsearch = "ok" if index.ping() else "unavailable"
    # shortcut: langgraph is in-process, so "ok" only means the runtime imports; a failing
    # graph run shows up in the chat stream instead.
    langgraph = "ok" if importlib.util.find_spec("langgraph") else "unavailable"
    return {
        "status": "ok",
        "database": database,
        "elasticsearch": elasticsearch,
        "langgraph": langgraph,
        # Reported, not a health check: tracing being off never blocks the app.
        "langsmith": LangSmithObservability(get_settings()).status,
    }


@router.post("/api/v1/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    engine: Engine = Depends(get_cached_engine),
    vector_store: HybridRAGRetriever = Depends(get_vector_store),
    conversations: ConversationService = Depends(get_conversation_service),
    metrics: MetricsService = Depends(get_metrics_service),
) -> ChatResponse:
    """Run the multi-agent graph for a user chat message."""
    started = time.perf_counter()
    conversation_id = request.conversation_id or conversations.create_id()
    logger.info(
        "Chat request received",
        conversation_id=conversation_id,
        message_preview=request.message[:120],
    )
    graph = EnergyOpsGraph(engine, vector_store)
    conversations.add_message(conversation_id, "user", request.message)

    state = graph.invoke(request.message, conversation_id)
    latency_ms = round((time.perf_counter() - started) * 1000, 2)
    metrics.record_chat_completion(
        intent=state.get("intent", "unknown"),
        selected_agents=state.get("selected_agents", []),
        latency_ms=latency_ms,
        had_errors=bool(state.get("errors")),
    )
    logger.info(
        "Chat request completed",
        conversation_id=conversation_id,
        intent=state.get("intent", "unknown"),
        selected_agents=state.get("selected_agents", []),
        latency_ms=latency_ms,
        errors_count=len(state.get("errors", [])),
    )

    answer = state.get("final_answer") or "Aucune réponse générée."
    conversations.add_message(
        conversation_id,
        "assistant",
        answer,
        {"agents": state.get("selected_agents", []), "intent": state.get("intent")},
    )
    return ChatResponse(
        conversation_id=conversation_id,
        intent=state.get("intent", "unknown"),
        selected_agents=state.get("selected_agents", []),
        answer=answer,
        citations=state.get("citations", []),
        retrieved_documents=state.get("retrieved_documents", []),
        sql_query=state.get("sql_query"),
        sql_results=state.get("sql_results", []),
        analysis_results=state.get("analysis_results"),
        web_results=state.get("web_results"),
        errors=state.get("errors", []),
        latency_ms=latency_ms,
    )


@router.post("/api/v1/chat/stream")
def chat_stream(
    request: ChatRequest,
    engine: Engine = Depends(get_cached_engine),
    vector_store: HybridRAGRetriever = Depends(get_vector_store),
    conversations: ConversationService = Depends(get_conversation_service),
    metrics: MetricsService = Depends(get_metrics_service),
) -> StreamingResponse:
    """Run the multi-agent graph and stream its progress as Server-Sent Events."""
    conversation_id = request.conversation_id or conversations.create_id()
    graph = EnergyOpsGraph(engine, vector_store)

    async def events():
        started = time.perf_counter()
        final_state: dict = {}
        failed = False
        await asyncio.to_thread(conversations.add_message, conversation_id, "user", request.message)
        yield _sse(
            {
                "type": "run_start",
                "ts": time.time() * 1000,
                "conversation_id": conversation_id,
                "question": request.message,
            }
        )
        try:
            async for event in normalize_events(
                graph.astream_events(request.message, conversation_id), final_state
            ):
                yield _sse(event)
        except Exception as exc:  # noqa: BLE001
            failed = True
            logger.exception("Chat stream failed", conversation_id=conversation_id)
            yield _sse({"type": "error", "ts": time.time() * 1000, "message": str(exc)[:300]})
        latency_ms = round((time.perf_counter() - started) * 1000, 2)
        metrics.record_chat_completion(
            intent=final_state.get("intent", "unknown"),
            selected_agents=final_state.get("selected_agents", []),
            latency_ms=latency_ms,
            had_errors=failed or bool(final_state.get("errors")),
        )
        if failed:
            return
        answer = final_state.get("final_answer") or "Aucune réponse générée."
        await asyncio.to_thread(
            conversations.add_message,
            conversation_id,
            "assistant",
            answer,
            {"agents": final_state.get("selected_agents", []), "intent": final_state.get("intent")},
        )
        yield _sse(
            {
                "type": "done",
                "ts": time.time() * 1000,
                "total_ms": latency_ms,
                "conversation_id": conversation_id,
            }
        )

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def _sse(event: dict) -> str:
    """Format one event as a Server-Sent Events data frame."""
    return f"data: {json.dumps(event, ensure_ascii=False, default=str)}\n\n"


@router.post("/api/v1/documents/upload", response_model=DocumentInfo)
def upload_document(
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
    vector_store: HybridRAGRetriever = Depends(get_vector_store),
) -> DocumentInfo:
    """Upload a PDF or text file and add it to the local RAG index."""
    if file.content_type not in {"application/pdf", "text/plain"}:
        raise HTTPException(status_code=400, detail="Only PDF and text files are supported.")
    settings.sample_docs_path.mkdir(parents=True, exist_ok=True)
    destination = settings.sample_docs_path / Path(file.filename or "document.txt").name
    max_bytes = settings.max_upload_mb * 1024 * 1024
    with destination.open("wb") as output:
        shutil.copyfileobj(file.file, output)
    if destination.stat().st_size > max_bytes:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="File exceeds upload size limit.")
    document_id = vector_store.add_file(destination)
    info = next(doc for doc in vector_store.list_documents() if doc["document_id"] == document_id)
    return DocumentInfo(**info)


@router.get("/api/v1/documents", response_model=list[DocumentInfo])
def list_documents(
    vector_store: HybridRAGRetriever = Depends(get_vector_store),
) -> list[DocumentInfo]:
    """List documents currently known by the hybrid RAG retriever."""
    return [DocumentInfo(**item) for item in vector_store.list_documents()]


@router.delete("/api/v1/documents/{document_id}")
def delete_document(
    document_id: str, vector_store: HybridRAGRetriever = Depends(get_vector_store)
) -> dict:
    """Delete an indexed document by id."""
    deleted = vector_store.delete_document(document_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"deleted": True}


@router.get("/api/v1/conversations")
def list_conversations(
    conversations: ConversationService = Depends(get_conversation_service),
) -> list[dict]:
    """List stored conversation summaries."""
    return conversations.list_conversations()


@router.get("/api/v1/conversations/{conversation_id}")
def get_conversation(
    conversation_id: str,
    conversations: ConversationService = Depends(get_conversation_service),
) -> dict:
    """Return one stored conversation by id."""
    conversation = conversations.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return conversation


@router.post("/api/v1/feedback")
def feedback(
    request: FeedbackRequest,
    conversations: ConversationService = Depends(get_conversation_service),
) -> dict:
    """Record user feedback for a chat response."""
    conversations.add_feedback(request.conversation_id, request.model_dump())
    return {"status": "recorded"}


@router.get("/api/v1/metrics", response_model=MetricsResponse)
def metrics(
    metrics_service: MetricsService = Depends(get_metrics_service),
    conversations: ConversationService = Depends(get_conversation_service),
) -> MetricsResponse:
    """Return request, error and routing metrics, plus the share of answers rated resolved."""
    stats = conversations.feedback_stats()
    rated = stats["resolved"] + stats["unresolved"]
    rate = round(100 * stats["resolved"] / rated, 1) if rated else None
    return MetricsResponse(**metrics_service.snapshot(), **stats, resolution_rate=rate)
