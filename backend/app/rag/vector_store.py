"""Hybrid RAG retriever with Elasticsearch or local fallback search."""

import json
import math
import uuid
from pathlib import Path
from typing import Any

import numpy as np
from rank_bm25 import BM25Okapi

from backend.app.rag.document_loader import chunk_text, extract_text_by_page
from backend.app.rag.elasticsearch_index import (
    ElasticsearchHybridIndex,
    ElasticsearchHybridSearchConfig,
)
from backend.app.schemas.chat import RetrievedDocument


class HybridRAGRetriever:
    """Retrieve RAG documents with sparse and dense search signals.

    Elasticsearch is the production-oriented backend because it supports BM25
    and dense vector scoring in one index. The local BM25/dense path stays as a
    fallback for tests and offline development.
    """

    def __init__(
        self,
        metadata_path: Path,
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        semantic_backend: str = "local",
        search_mode: str = "hybrid",
        sparse_weight: float = 0.45,
        dense_weight: float = 0.55,
        default_top_k: int = 4,
        chunk_size: int = 900,
        chunk_overlap: int = 120,
        elasticsearch_index: ElasticsearchHybridIndex | None = None,
    ):
        """Initialize local metadata, sparse indexes and optional Elasticsearch backend."""
        self.metadata_path = metadata_path
        self.embedding_model = embedding_model
        self.semantic_backend = semantic_backend.lower()
        self.search_mode = search_mode.lower()
        self.sparse_weight = sparse_weight
        self.dense_weight = dense_weight
        self.default_top_k = default_top_k
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.elasticsearch_index = elasticsearch_index
        self._embedding_backend: Any | None = None
        self._embedding_unavailable = False
        self.metadata_path.parent.mkdir(parents=True, exist_ok=True)
        self._documents: list[RetrievedDocument] = []
        self._tokenized_documents: list[list[str]] = []
        self._bm25: BM25Okapi | None = None
        self._dense_embeddings: np.ndarray | None = None
        self._dense_dirty = True
        self.load()

    def load(self) -> None:
        """Load persisted chunk metadata and rebuild local search indexes."""
        if not self.metadata_path.exists():
            self._documents = []
            self._refresh_indexes()
            return
        raw = json.loads(self.metadata_path.read_text(encoding="utf-8"))
        self._documents = [RetrievedDocument(**item) for item in raw]
        self._refresh_indexes()

    def save(self) -> None:
        """Persist chunk metadata to disk."""
        payload = [doc.model_dump() for doc in self._documents]
        self.metadata_path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")

    def list_documents(self) -> list[dict]:
        """Return one summary row per indexed source document."""
        grouped: dict[str, dict] = {}
        for chunk in self._documents:
            item = grouped.setdefault(
                chunk.document_id,
                {
                    "document_id": chunk.document_id,
                    "filename": chunk.filename,
                    "title": chunk.title,
                    "chunks": 0,
                    "status": "indexed",
                },
            )
            item["chunks"] += 1
        return list(grouped.values())

    def add_file(self, path: Path, title: str | None = None) -> str:
        """Chunk, persist and semantically index a PDF or text document."""
        document_id = uuid.uuid4().hex
        replaced_chunk_ids = [
            doc.chunk_id for doc in self._documents if doc.filename == path.name
        ]
        self._documents = [doc for doc in self._documents if doc.filename != path.name]
        if replaced_chunk_ids and self.elasticsearch_index:
            self.elasticsearch_index.delete_document(replaced_chunk_ids)
        for page, text in extract_text_by_page(path):
            for index, chunk in enumerate(chunk_text(text, self.chunk_size, self.chunk_overlap)):
                self._documents.append(
                    RetrievedDocument(
                        document_id=document_id,
                        filename=path.name,
                        title=title or path.stem.replace("_", " ").title(),
                        page=page,
                        section=None,
                        chunk_id=f"{document_id}-{page}-{index}",
                        source=str(path),
                        text=chunk,
                    )
                )
        self.save()
        self._refresh_indexes()
        self.sync_semantic_index()
        return document_id

    def delete_document(self, document_id: str) -> bool:
        """Delete a document from local metadata and Elasticsearch when configured."""
        before = len(self._documents)
        deleted_chunk_ids = [
            doc.chunk_id for doc in self._documents if doc.document_id == document_id
        ]
        self._documents = [doc for doc in self._documents if doc.document_id != document_id]
        self.save()
        self._refresh_indexes()
        if self.elasticsearch_index:
            self.elasticsearch_index.delete_document(deleted_chunk_ids)
        return len(self._documents) < before

    def search(self, query: str, top_k: int = 4) -> list[RetrievedDocument]:
        """Search documents with sparse, dense or hybrid ranking."""
        limit = top_k or self.default_top_k
        elasticsearch_results = self._search_elasticsearch(query, limit)
        if elasticsearch_results:
            return elasticsearch_results

        if not self._documents:
            return []

        sparse_scores = self._sparse_scores(query)
        dense_scores = self._dense_scores(query)

        if self.search_mode == "sparse":
            final_scores = sparse_scores
        elif self.search_mode == "dense" and dense_scores is not None:
            final_scores = dense_scores
        elif dense_scores is not None:
            final_scores = (
                self.sparse_weight * _normalize(sparse_scores)
                + self.dense_weight * _normalize(dense_scores)
            )
        else:
            final_scores = sparse_scores

        ranked = [
            (float(score), doc)
            for score, doc in zip(final_scores, self._documents, strict=True)
            if score > 0
        ]
        ranked.sort(key=lambda item: item[0], reverse=True)
        return [doc.model_copy(update={"score": round(score, 4)}) for score, doc in ranked[:limit]]

    def _refresh_indexes(self) -> None:
        """Rebuild local BM25 and mark dense embeddings as stale."""
        self._tokenized_documents = [_tokens(doc.text) for doc in self._documents]
        self._bm25 = BM25Okapi(self._tokenized_documents) if self._tokenized_documents else None
        self._dense_embeddings = None
        self._dense_dirty = True

    def _sparse_scores(self, query: str) -> np.ndarray:
        """Return normalized sparse scores using BM25 plus lexical cosine."""
        lexical_scores = np.array(
            [_cosine_like(_term_counts(query), _term_counts(doc.text)) for doc in self._documents],
            dtype=float,
        )
        if not self._bm25:
            return lexical_scores
        bm25_scores = np.array(self._bm25.get_scores(_tokens(query)), dtype=float)
        return _normalize(bm25_scores) + _normalize(lexical_scores)

    def _dense_scores(self, query: str) -> np.ndarray | None:
        """Return dense semantic scores from local embeddings."""
        if self.search_mode == "sparse":
            return None
        if self._dense_dirty:
            self._dense_embeddings = self._embed_texts([doc.text for doc in self._documents])
            self._dense_dirty = False
        if self._dense_embeddings is None:
            return None
        query_embedding = self._embed_texts([query])
        if query_embedding is None:
            return None
        return np.dot(self._dense_embeddings, query_embedding[0])

    def _embed_texts(self, texts: list[str]) -> np.ndarray | None:
        """Embed text with the configured model, L2-normalised for cosine search."""
        if not texts or self.search_mode == "sparse" or self._embedding_unavailable:
            return None
        model = self._get_embedding_backend()
        if model is None:
            return None
        embeddings = np.asarray(list(model.embed(texts)), dtype=float)
        return embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)

    @property
    def dense_available(self) -> bool:
        """Whether the embedding model loads, i.e. dense and hybrid modes really use vectors."""
        return self._get_embedding_backend() is not None

    def _get_embedding_backend(self) -> Any | None:
        """Load the local embedding model lazily."""
        if self._embedding_backend is not None:
            return self._embedding_backend
        # fastembed runs the same model through ONNX: same vectors, no PyTorch (~1.5 GB).
        try:
            from fastembed import TextEmbedding
        except ImportError:
            self._embedding_unavailable = True
            return None
        try:
            self._embedding_backend = TextEmbedding(self.embedding_model)
        except Exception:  # noqa: BLE001
            self._embedding_unavailable = True
            return None
        return self._embedding_backend

    def sync_semantic_index(self) -> None:
        """Synchronize all local chunks to the configured semantic backend."""
        if self.semantic_backend != "elasticsearch" or not self.elasticsearch_index:
            return
        embeddings = self._embed_texts([doc.text for doc in self._documents])
        self.elasticsearch_index.upsert_documents(self._documents, embeddings)

    def _search_elasticsearch(self, query: str, top_k: int) -> list[RetrievedDocument]:
        """Search Elasticsearch when configured and fall back silently when unavailable."""
        if self.semantic_backend != "elasticsearch" or not self.elasticsearch_index:
            return []
        query_embedding = None
        if self.search_mode != "sparse":
            embeddings = self._embed_texts([query])
            if embeddings is not None:
                query_embedding = embeddings[0]
        return self.elasticsearch_index.search(
            query=query,
            query_embedding=query_embedding,
            top_k=top_k,
            config=ElasticsearchHybridSearchConfig(
                search_mode=self.search_mode,
                sparse_weight=self.sparse_weight,
                dense_weight=self.dense_weight,
            ),
        )


def _tokens(text: str) -> list[str]:
    """Tokenize text for sparse lexical scoring."""
    tokens = []
    for raw in text.lower().replace("-", " ").split():
        token = "".join(ch for ch in raw if ch.isalnum())
        if len(token) < 2:
            continue
        tokens.append(token)
    return tokens


def _term_counts(text: str) -> dict[str, int]:
    """Count normalized lexical terms in a string."""
    counts: dict[str, int] = {}
    for token in _tokens(text):
        counts[token] = counts.get(token, 0) + 1
    return counts


def _cosine_like(left: dict[str, int], right: dict[str, int]) -> float:
    """Compute a small cosine-like lexical similarity score."""
    common = set(left) & set(right)
    numerator = sum(left[t] * right[t] for t in common)
    left_norm = math.sqrt(sum(v * v for v in left.values()))
    right_norm = math.sqrt(sum(v * v for v in right.values()))
    if not left_norm or not right_norm:
        return 0.0
    return numerator / (left_norm * right_norm)


def _normalize(scores: np.ndarray) -> np.ndarray:
    """Normalize a score vector to the [0, 1] range."""
    if not len(scores):
        return scores
    minimum = float(scores.min())
    maximum = float(scores.max())
    if math.isclose(maximum, minimum):
        if maximum > 0:
            return np.ones_like(scores, dtype=float)
        return np.zeros_like(scores, dtype=float)
    return (scores - minimum) / (maximum - minimum)


LocalVectorStore = HybridRAGRetriever
"""Backward-compatible alias for older imports."""
