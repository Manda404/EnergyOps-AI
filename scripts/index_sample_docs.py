"""Index sample documents into the EnergyOps-AI hybrid RAG retriever."""

from backend.app.core.settings import get_settings
from backend.app.rag.elasticsearch_index import ElasticsearchHybridIndex
from backend.app.rag.vector_store import HybridRAGRetriever


def main() -> None:
    """Index local sample PDFs/TXT files and sync Elasticsearch when configured."""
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
    store = HybridRAGRetriever(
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
    for path in settings.sample_docs_path.glob("*"):
        if path.suffix.lower() in {".txt", ".pdf"}:
            store.add_file(path)
            print(f"Indexed {path}")


if __name__ == "__main__":
    main()
