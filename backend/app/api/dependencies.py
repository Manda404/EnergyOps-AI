"""Dependency factories used by the EnergyOps-AI API routes."""

from functools import lru_cache

from sqlalchemy.engine import Engine

from backend.app.core.settings import get_settings
from backend.app.database.session import create_db_engine
from backend.app.rag.elasticsearch_index import ElasticsearchHybridIndex
from backend.app.rag.vector_store import HybridRAGRetriever
from backend.app.services.conversation_service import ConversationService
from backend.app.services.metrics_service import MetricsService


@lru_cache
def get_cached_engine() -> Engine:
    """Return a cached PostgreSQL engine for request handlers."""
    return create_db_engine()


@lru_cache
def get_vector_store() -> HybridRAGRetriever:
    """Return the configured hybrid RAG retriever."""
    settings = get_settings()
    elasticsearch_index = None
    if settings.rag_semantic_backend == "elasticsearch":
        elasticsearch_index = ElasticsearchHybridIndex(
            url=settings.elasticsearch_url,
            index_name=settings.elasticsearch_index_name,
            embedding_dimension=settings.elasticsearch_embedding_dimension,
            username=settings.elasticsearch_username,
            password=settings.elasticsearch_password,
            api_key=settings.elasticsearch_api_key,
            request_timeout=settings.elasticsearch_request_timeout,
        )
    return HybridRAGRetriever(
        settings.vector_metadata_path,
        embedding_model=settings.embedding_model,
        semantic_backend=settings.rag_semantic_backend,
        search_mode=settings.rag_search_mode,
        sparse_weight=settings.rag_sparse_weight,
        dense_weight=settings.rag_dense_weight,
        default_top_k=settings.rag_top_k,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        elasticsearch_index=elasticsearch_index,
    )


@lru_cache
def get_conversation_service() -> ConversationService:
    """Return the conversation persistence service."""
    return ConversationService()


@lru_cache
def get_metrics_service() -> MetricsService:
    """Return the metrics and monitoring service."""
    settings = get_settings()
    return MetricsService(
        redis_url=settings.redis_url,
        monitoring_enabled=settings.monitoring_enabled,
        event_ttl_seconds=settings.monitoring_event_ttl_seconds,
    )
