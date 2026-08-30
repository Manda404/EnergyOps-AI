"""Tests for Elasticsearch hybrid retrieval behavior."""

import numpy as np

from backend.app.rag.elasticsearch_index import (
    ElasticsearchHybridIndex,
    ElasticsearchHybridSearchConfig,
)


def test_elasticsearch_index_without_url_is_unavailable():
    """The Elasticsearch adapter should stay inert when no URL is configured."""
    index = ElasticsearchHybridIndex(
        url="",
        index_name="energyops-ai-documents",
        embedding_dimension=384,
    )

    assert not index.available
    assert (
        index.search(
            query="Que signifie RC-51 ?",
            query_embedding=None,
            top_k=3,
            config=ElasticsearchHybridSearchConfig(
                search_mode="sparse",
                sparse_weight=0.45,
                dense_weight=0.55,
            ),
        )
        == []
    )


def test_elasticsearch_sparse_query_body_does_not_require_embedding():
    """Sparse mode should build a plain BM25 match query."""
    index = ElasticsearchHybridIndex(
        url="http://localhost:9200",
        index_name="energyops-ai-documents",
        embedding_dimension=384,
    )

    body = index._build_search_body(
        query="Que signifie RC-51 ?",
        query_embedding=None,
        top_k=4,
        config=ElasticsearchHybridSearchConfig(
            search_mode="sparse",
            sparse_weight=0.45,
            dense_weight=0.55,
        ),
    )

    assert body["size"] == 4
    assert body["query"]["match"]["text"]["query"] == "Que signifie RC-51 ?"


def test_elasticsearch_hybrid_query_body_combines_sparse_and_dense_scores():
    """Hybrid mode should combine a BM25 clause and a vector-scoring clause."""
    index = ElasticsearchHybridIndex(
        url="http://localhost:9200",
        index_name="energyops-ai-documents",
        embedding_dimension=2,
    )

    body = index._build_search_body(
        query="terminal offline",
        query_embedding=np.asarray([0.1, 0.9]),
        top_k=5,
        config=ElasticsearchHybridSearchConfig(
            search_mode="hybrid",
            sparse_weight=0.4,
            dense_weight=0.6,
        ),
    )

    should = body["query"]["bool"]["should"]
    match_clause = should[0]["match"]["text"]
    script = should[1]["script_score"]["script"]
    assert body["size"] == 5
    assert match_clause["boost"] == 0.4
    assert "cosineSimilarity" in script["source"]
    assert script["params"]["dense_weight"] == 0.6
