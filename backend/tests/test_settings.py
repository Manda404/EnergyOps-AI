from backend.app.core.settings import _flatten_yaml


def test_flattens_grouped_yaml_settings():
    flattened = _flatten_yaml(
        {
            "app": {"name": "EnergyOps-AI"},
            "elasticsearch": {
                "url": "http://localhost:9200",
                "index_name": "energyops-ai-documents",
                "embedding_dimension": 384,
            },
            "rag": {"chunk_size": 1200, "search_mode": "hybrid"},
            "redis": {"url": "redis://localhost:6379/0"},
            "langsmith": {
                "enabled": True,
                "project": "EnergyOps-AI",
                "endpoint": "https://api.smith.langchain.com",
                "tags": ["local", "test"],
            },
            "sql": {"text_to_sql_enabled": True},
            "paths": {"sample_docs_path": "data/sample_docs"},
            "llm": {"provider": "groq", "router_enabled": True},
            "web_search": {"enabled": True, "provider": "tavily"},
            "logging": {
                "level": "DEBUG",
                "file_path": "logs/EnergyOps-AI.log",
                "rotation": "10 MB",
                "retention": "14 days",
                "enqueue": True,
            },
        }
    )

    assert flattened["app_name"] == "EnergyOps-AI"
    assert flattened["elasticsearch_url"] == "http://localhost:9200"
    assert flattened["elasticsearch_index_name"] == "energyops-ai-documents"
    assert flattened["elasticsearch_embedding_dimension"] == 384
    assert flattened["chunk_size"] == 1200
    assert flattened["rag_search_mode"] == "hybrid"
    assert flattened["redis_url"] == "redis://localhost:6379/0"
    assert flattened["langsmith_enabled"] is True
    assert flattened["langsmith_project"] == "EnergyOps-AI"
    assert flattened["langsmith_tags"] == ["local", "test"]
    assert flattened["sample_docs_path"] == "data/sample_docs"
    assert flattened["sql_text_to_sql_enabled"] is True
    assert flattened["llm_provider"] == "groq"
    assert flattened["llm_router_enabled"] is True
    assert flattened["web_search_enabled"] is True
    assert flattened["web_search_provider"] == "tavily"
    assert flattened["log_level"] == "DEBUG"
    assert flattened["log_file_path"] == "logs/EnergyOps-AI.log"
    assert flattened["log_rotation"] == "10 MB"
    assert flattened["log_retention"] == "14 days"
    assert flattened["log_enqueue"] is True
