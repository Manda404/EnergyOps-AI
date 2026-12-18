"""Application settings loaded from YAML, .env and environment variables."""

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource, SettingsConfigDict

DEFAULT_CONFIG_PATH = Path("config/settings.yaml")


def _yaml_settings() -> dict[str, Any]:
    """Load non-secret settings from the configured YAML file."""
    config_path = Path(os.getenv("CONFIG_YAML_PATH", DEFAULT_CONFIG_PATH))
    if not config_path.exists():
        return {}
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        return {}
    return _flatten_yaml(raw)


def _flatten_yaml(raw: dict[str, Any]) -> dict[str, Any]:
    """Flatten grouped YAML settings into Pydantic field names."""
    key_map = {
        ("app", "name"): "app_name",
        ("app", "env"): "app_env",
        ("app", "api_v1_prefix"): "api_v1_prefix",
        ("app", "cors_origins"): "cors_origins",
        ("postgres", "host"): "postgres_host",
        ("postgres", "port"): "postgres_port",
        ("postgres", "db"): "postgres_db",
        ("postgres", "user"): "postgres_user",
        ("mongodb", "uri"): "mongodb_uri",
        ("mongodb", "db"): "mongodb_db",
        ("redis", "url"): "redis_url",
        ("monitoring", "enabled"): "monitoring_enabled",
        ("monitoring", "event_ttl_seconds"): "monitoring_event_ttl_seconds",
        ("langsmith", "enabled"): "langsmith_enabled",
        ("langsmith", "project"): "langsmith_project",
        ("langsmith", "endpoint"): "langsmith_endpoint",
        ("langsmith", "tags"): "langsmith_tags",
        ("elasticsearch", "url"): "elasticsearch_url",
        ("elasticsearch", "index_name"): "elasticsearch_index_name",
        ("elasticsearch", "embedding_dimension"): "elasticsearch_embedding_dimension",
        ("elasticsearch", "request_timeout"): "elasticsearch_request_timeout",
        ("rag", "embedding_model"): "embedding_model",
        ("rag", "semantic_backend"): "rag_semantic_backend",
        ("rag", "chunk_size"): "chunk_size",
        ("rag", "chunk_overlap"): "chunk_overlap",
        ("rag", "search_mode"): "rag_search_mode",
        ("rag", "top_k"): "rag_top_k",
        ("rag", "sparse_weight"): "rag_sparse_weight",
        ("rag", "dense_weight"): "rag_dense_weight",
        ("rag", "max_upload_mb"): "max_upload_mb",
        ("sql", "default_limit"): "sql_default_limit",
        ("sql", "timeout_seconds"): "sql_timeout_seconds",
        ("sql", "text_to_sql_enabled"): "sql_text_to_sql_enabled",
        ("llm", "provider"): "llm_provider",
        ("llm", "model"): "llm_model",
        ("llm", "router_enabled"): "llm_router_enabled",
        ("llm", "synthesis_enabled"): "llm_synthesis_enabled",
        ("llm", "timeout_seconds"): "llm_timeout_seconds",
        ("llm", "model_question_answering"): "model_question_answering",
        ("llm", "model_reasoning"): "model_reasoning",
        ("web_search", "enabled"): "web_search_enabled",
        ("web_search", "provider"): "web_search_provider",
        ("logging", "level"): "log_level",
        ("logging", "file_path"): "log_file_path",
        ("logging", "rotation"): "log_rotation",
        ("logging", "retention"): "log_retention",
        ("logging", "enqueue"): "log_enqueue",
    }
    flattened: dict[str, Any] = {}
    for group, value in raw.items():
        if group == "paths" and isinstance(value, dict):
            flattened.update(value)
            continue
        if isinstance(value, dict):
            for key, item in value.items():
                flattened[key_map.get((group, key), f"{group}_{key}")] = item
            continue
        flattened[group] = value
    return flattened


class Settings(BaseSettings):
    """Runtime configuration for the EnergyOps-AI backend."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Prefer environment and .env overrides before non-secret YAML defaults."""
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            _yaml_settings,
            file_secret_settings,
        )

    app_name: str = "EnergyOps-AI"
    app_env: str = "local"
    api_v1_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:3002,http://127.0.0.1:3002"

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "energyops"
    postgres_user: str = "energyops"
    postgres_password: str = "energyops_password"

    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "energyops"

    redis_url: str = "redis://localhost:6379/0"
    monitoring_enabled: bool = True
    monitoring_event_ttl_seconds: int = 86400
    langsmith_enabled: bool = True
    langsmith_api_key: SecretStr | None = None
    langsmith_project: str = "EnergyOps-AI"
    langsmith_endpoint: str = "https://api.smith.langchain.com"
    langsmith_tags: list[str] = Field(default_factory=lambda: ["local", "energyops-ai"])
    # Production controls, exported to the LangSmith SDK under the same env names.
    langsmith_workspace_id: str | None = None
    langsmith_tracing_sampling_rate: float | None = Field(default=None, ge=0, le=1)
    langsmith_hide_inputs: bool = False
    langsmith_hide_outputs: bool = False

    vector_index_path: Path = Path("data/vector_store/faiss.index")
    vector_metadata_path: Path = Path("data/vector_store/metadata.json")
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    rag_semantic_backend: str = "elasticsearch"
    chunk_size: int = 900
    chunk_overlap: int = 120
    rag_search_mode: str = "hybrid"
    rag_top_k: int = 4
    rag_sparse_weight: float = 0.45
    rag_dense_weight: float = 0.55
    max_upload_mb: int = 10
    sql_default_limit: int = 100
    sql_timeout_seconds: int = 5
    sql_text_to_sql_enabled: bool = False
    sample_docs_path: Path = Path("data/sample_docs")
    synthetic_data_path: Path = Path("data/synthetic")

    llm_provider: str = "local"
    llm_router_enabled: bool = False
    llm_synthesis_enabled: bool = False
    llm_timeout_seconds: int = 30
    llm_model: str = "llama-3.3-70b-versatile"
    model_question_answering: str = "Qwen/Qwen2.5-7B-Instruct"
    model_reasoning: str = "deepseek-ai/DeepSeek-V4-Pro"
    model_embedding: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        validation_alias=AliasChoices("MODEL_EMBEDDING", "EMBEDDING_MODEL"),
    )
    anthropic_api_key: SecretStr | None = None
    groq_whisper_model: str = "whisper-large-v3-turbo"
    groq_api_key: SecretStr | None = None
    huggingface_api_key: SecretStr | None = None
    google_api_key: SecretStr | None = None
    elasticsearch_url: str = "http://localhost:9200"
    elasticsearch_index_name: str = "energyops-ai-documents"
    elasticsearch_username: str | None = None
    elasticsearch_password: SecretStr | None = None
    elasticsearch_api_key: SecretStr | None = None
    elasticsearch_embedding_dimension: int = 384
    elasticsearch_request_timeout: int = 10

    web_search_enabled: bool = False
    web_search_provider: str = "disabled"
    you_api_key: SecretStr | None = None
    tavily_api_key: SecretStr | None = None

    log_level: str = Field(default="INFO")
    log_file_path: Path = Path("logs/EnergyOps-AI.log")
    log_rotation: str = "10 MB"
    log_retention: str = "14 days"
    log_enqueue: bool = True

    @property
    def database_url(self) -> str:
        """Build the SQLAlchemy PostgreSQL connection URL."""
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def cors_origin_list(self) -> list[str]:
        """Return configured CORS origins as a list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return the cached application settings instance."""
    return Settings()
