"""Elasticsearch hybrid retrieval index for EnergyOps-AI documents."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from pydantic import SecretStr

from backend.app.schemas.chat import RetrievedDocument


@dataclass(frozen=True)
class ElasticsearchHybridSearchConfig:
    """Search weights and mode used for one Elasticsearch retrieval call."""

    search_mode: str
    sparse_weight: float
    dense_weight: float


class ElasticsearchHybridIndex:
    """Store chunks in Elasticsearch and retrieve with BM25 plus dense vectors."""

    def __init__(
        self,
        url: str,
        index_name: str,
        embedding_dimension: int,
        username: str | None = None,
        password: SecretStr | None = None,
        api_key: SecretStr | None = None,
        request_timeout: int = 10,
    ) -> None:
        """Store Elasticsearch connection settings without connecting immediately."""
        self.url = url.strip()
        self.index_name = index_name
        self.embedding_dimension = embedding_dimension
        self.username = username
        self.password = password
        self.api_key = api_key
        self.request_timeout = request_timeout
        self._client: Any | None = None
        self._unavailable = False

    @property
    def available(self) -> bool:
        """Return whether Elasticsearch can be attempted for this process."""
        return bool(self.url) and not self._unavailable

    def upsert_documents(
        self,
        documents: list[RetrievedDocument],
        embeddings: np.ndarray | None,
    ) -> None:
        """Create the index when needed and upsert document chunks with embeddings."""
        if not documents or embeddings is None or not self.available:
            return
        client = self._get_client()
        if client is None:
            return
        self._ensure_index(client)
        actions = []
        for doc, embedding in zip(documents, embeddings, strict=True):
            actions.append(
                {
                    "_op_type": "index",
                    "_index": self.index_name,
                    "_id": doc.chunk_id,
                    "_source": {
                        "document_id": doc.document_id,
                        "filename": doc.filename,
                        "title": doc.title or "",
                        "page": doc.page,
                        "section": doc.section,
                        "chunk_id": doc.chunk_id,
                        "source": doc.source or "",
                        "text": doc.text,
                        "embedding": embedding.astype(float).tolist(),
                    },
                }
            )
        try:
            from elasticsearch.helpers import bulk

            bulk(client, actions, request_timeout=self.request_timeout)
            client.indices.refresh(index=self.index_name)
        except Exception:  # noqa: BLE001
            self._unavailable = True

    def delete_document(self, chunk_ids: list[str]) -> None:
        """Delete indexed chunks from Elasticsearch by chunk id."""
        if not chunk_ids or not self.available:
            return
        client = self._get_client()
        if client is None:
            return
        actions = [
            {"_op_type": "delete", "_index": self.index_name, "_id": chunk_id}
            for chunk_id in chunk_ids
        ]
        try:
            from elasticsearch.helpers import bulk

            bulk(client, actions, ignore_status=(404,), request_timeout=self.request_timeout)
            client.indices.refresh(index=self.index_name)
        except Exception:  # noqa: BLE001
            self._unavailable = True

    def search(
        self,
        query: str,
        query_embedding: np.ndarray | None,
        top_k: int,
        config: ElasticsearchHybridSearchConfig,
    ) -> list[RetrievedDocument]:
        """Search Elasticsearch with sparse BM25, dense vector scoring or both."""
        if not self.available:
            return []
        client = self._get_client()
        if client is None:
            return []
        self._ensure_index(client)
        body = self._build_search_body(query, query_embedding, top_k, config)
        try:
            response = client.search(index=self.index_name, body=body)
        except Exception:  # noqa: BLE001
            self._unavailable = True
            return []
        hits = response.get("hits", {}).get("hits", [])
        return [self._hit_to_document(hit) for hit in hits]

    def _build_search_body(
        self,
        query: str,
        query_embedding: np.ndarray | None,
        top_k: int,
        config: ElasticsearchHybridSearchConfig,
    ) -> dict[str, Any]:
        """Build a portable Elasticsearch query for sparse, dense or hybrid retrieval."""
        sparse_query: dict[str, Any] = {
            "match": {
                "text": {
                    "query": query,
                    "operator": "or",
                }
            }
        }
        if config.search_mode == "sparse" or query_embedding is None:
            return {"size": top_k, "query": sparse_query}

        dense_score = "cosineSimilarity(params.query_vector, 'embedding') + 1.0"
        if config.search_mode == "dense":
            return {
                "size": top_k,
                "query": {
                    "script_score": {
                        "query": {"match_all": {}},
                        "script": {
                            "source": dense_score,
                            "params": {"query_vector": query_embedding.astype(float).tolist()},
                        },
                    }
                },
            }

        return {
            "size": top_k,
            "query": {
                "bool": {
                    "should": [
                        {
                            "match": {
                                "text": {
                                    "query": query,
                                    "operator": "or",
                                    "boost": config.sparse_weight,
                                }
                            }
                        },
                        {
                            "script_score": {
                                "query": {"match_all": {}},
                                "script": {
                                    "source": f"params.dense_weight * ({dense_score})",
                                    "params": {
                                        "query_vector": query_embedding.astype(float).tolist(),
                                        "dense_weight": config.dense_weight,
                                    },
                                },
                            }
                        },
                    ]
                }
            },
        }

    def _ensure_index(self, client: Any) -> None:
        """Create the Elasticsearch document index if it does not exist."""
        if client.indices.exists(index=self.index_name):
            return
        client.indices.create(
            index=self.index_name,
            mappings={
                "properties": {
                    "document_id": {"type": "keyword"},
                    "filename": {"type": "keyword"},
                    "title": {"type": "text"},
                    "page": {"type": "integer"},
                    "section": {"type": "keyword"},
                    "chunk_id": {"type": "keyword"},
                    "source": {"type": "keyword"},
                    "text": {"type": "text"},
                    "embedding": {
                        "type": "dense_vector",
                        "dims": self.embedding_dimension,
                        "index": True,
                        "similarity": "cosine",
                    },
                }
            },
        )

    def _get_client(self) -> Any | None:
        """Create the Elasticsearch client lazily."""
        if self._unavailable:
            return None
        if self._client is not None:
            return self._client
        try:
            from elasticsearch import Elasticsearch

            self._client = Elasticsearch(self.url, **self._client_kwargs(self.request_timeout))
            if not self._client.ping():
                self._unavailable = True
                return None
        except Exception:  # noqa: BLE001
            self._unavailable = True
            return None
        return self._client

    def ping(self, timeout: float = 2) -> bool:
        """Live reachability check for /health; unlike search, it never latches unavailable."""
        try:
            from elasticsearch import Elasticsearch

            client = Elasticsearch(self.url, **self._client_kwargs(timeout))
        except Exception:  # noqa: BLE001
            return False
        # Two tries: a single JVM GC pause (seconds on a small heap) must not read as "down",
        # since the UI blocks every question while a service is down.
        for _ in range(2):
            try:
                if client.ping():
                    return True
            except Exception:  # noqa: BLE001
                pass
        return False

    def _client_kwargs(self, timeout: float) -> dict[str, Any]:
        """Connection options shared by the search client and the health ping."""
        kwargs: dict[str, Any] = {"request_timeout": timeout}
        if self.api_key and self.api_key.get_secret_value().strip():
            kwargs["api_key"] = self.api_key.get_secret_value()
        elif self.username and self.password:
            kwargs["basic_auth"] = (self.username, self.password.get_secret_value())
        return kwargs

    @staticmethod
    def _hit_to_document(hit: dict[str, Any]) -> RetrievedDocument:
        """Convert an Elasticsearch hit into a RetrievedDocument."""
        source = hit.get("_source", {})
        return RetrievedDocument(
            document_id=source.get("document_id", ""),
            filename=source.get("filename", ""),
            title=source.get("title") or None,
            page=source.get("page"),
            section=source.get("section"),
            chunk_id=source.get("chunk_id", hit.get("_id", "")),
            source=source.get("source") or None,
            text=source.get("text", ""),
            score=round(float(hit.get("_score", 0)), 4),
        )
