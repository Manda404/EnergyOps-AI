from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "EnergyOps AI"
    app_env: str = "local"
    api_v1_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "energyops"
    postgres_user: str = "energyops"
    postgres_password: str = "energyops_password"

    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "energyops"

    vector_index_path: Path = Path("data/vector_store/faiss.index")
    vector_metadata_path: Path = Path("data/vector_store/metadata.json")
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    max_upload_mb: int = 10
    sql_default_limit: int = 100
    sql_timeout_seconds: int = 5
    sample_docs_path: Path = Path("data/sample_docs")
    synthetic_data_path: Path = Path("data/synthetic")

    log_level: str = Field(default="INFO")

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
