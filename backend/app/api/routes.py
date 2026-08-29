import shutil
import time
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.engine import Engine

from backend.app.agents.graph import EnergyOpsGraph
from backend.app.api.dependencies import (
    get_cached_engine,
    get_conversation_service,
    get_metrics_service,
    get_vector_store,
)
from backend.app.core.settings import Settings, get_settings
from backend.app.database.session import ping_database
from backend.app.rag.vector_store import LocalVectorStore
from backend.app.schemas.chat import ChatRequest, ChatResponse, FeedbackRequest
from backend.app.schemas.documents import DocumentInfo
from backend.app.schemas.metrics import MetricsResponse
from backend.app.services.conversation_service import ConversationService
from backend.app.services.metrics_service import MetricsService

router = APIRouter()


@router.get("/health")
def health(engine: Engine = Depends(get_cached_engine)) -> dict:
    database = "ok"
    try:
        ping_database(engine)
    except Exception:  # noqa: BLE001
        database = "unavailable"
    return {"status": "ok", "database": database}


@router.post("/api/v1/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    engine: Engine = Depends(get_cached_engine),
    vector_store: LocalVectorStore = Depends(get_vector_store),
    conversations: ConversationService = Depends(get_conversation_service),
    metrics: MetricsService = Depends(get_metrics_service),
) -> ChatResponse:
    started = time.perf_counter()
    conversation_id = request.conversation_id or conversations.create_id()
    graph = EnergyOpsGraph(engine, vector_store)
    conversations.add_message(conversation_id, "user", request.message)

    state = graph.invoke(request.message, conversation_id)
    metrics.record_request(state.get("selected_agents", []))
    if state.get("errors"):
        metrics.record_error()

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
        errors=state.get("errors", []),
        latency_ms=round((time.perf_counter() - started) * 1000, 2),
    )


@router.post("/api/v1/documents/upload", response_model=DocumentInfo)
def upload_document(
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
    vector_store: LocalVectorStore = Depends(get_vector_store),
) -> DocumentInfo:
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
    vector_store: LocalVectorStore = Depends(get_vector_store),
) -> list[DocumentInfo]:
    return [DocumentInfo(**item) for item in vector_store.list_documents()]


@router.delete("/api/v1/documents/{document_id}")
def delete_document(
    document_id: str, vector_store: LocalVectorStore = Depends(get_vector_store)
) -> dict:
    deleted = vector_store.delete_document(document_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"deleted": True}


@router.get("/api/v1/conversations")
def list_conversations(
    conversations: ConversationService = Depends(get_conversation_service),
) -> list[dict]:
    return conversations.list_conversations()


@router.get("/api/v1/conversations/{conversation_id}")
def get_conversation(
    conversation_id: str,
    conversations: ConversationService = Depends(get_conversation_service),
) -> dict:
    conversation = conversations.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return conversation


@router.post("/api/v1/feedback")
def feedback(
    request: FeedbackRequest,
    conversations: ConversationService = Depends(get_conversation_service),
) -> dict:
    conversations.add_feedback(request.conversation_id, request.model_dump())
    return {"status": "recorded"}


@router.get("/api/v1/metrics", response_model=MetricsResponse)
def metrics(metrics_service: MetricsService = Depends(get_metrics_service)) -> MetricsResponse:
    return MetricsResponse(**metrics_service.snapshot())
