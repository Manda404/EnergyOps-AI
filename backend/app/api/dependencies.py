from functools import lru_cache

from sqlalchemy.engine import Engine

from backend.app.core.settings import get_settings
from backend.app.database.session import create_db_engine
from backend.app.rag.vector_store import LocalVectorStore
from backend.app.services.conversation_service import ConversationService
from backend.app.services.metrics_service import MetricsService


@lru_cache
def get_cached_engine() -> Engine:
    return create_db_engine()


@lru_cache
def get_vector_store() -> LocalVectorStore:
    return LocalVectorStore(get_settings().vector_metadata_path)


@lru_cache
def get_conversation_service() -> ConversationService:
    return ConversationService()


@lru_cache
def get_metrics_service() -> MetricsService:
    return MetricsService()

