"""Read-only SQL execution service for EnergyOps-AI."""

from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Engine

from backend.app.core.settings import get_settings
from backend.app.security.sql_validator import validate_readonly_sql


class SQLService:
    """Validate and execute approved SELECT statements against PostgreSQL."""

    def __init__(self, engine: Engine):
        """Store the database engine and application settings."""
        self.engine = engine
        self.settings = get_settings()

    def execute_readonly(self, sql: str) -> tuple[str, list[dict[str, Any]]]:
        """Validate a SQL statement and return normalized SQL plus result rows."""
        validation = validate_readonly_sql(sql, self.settings.sql_default_limit)
        if not validation.valid or validation.sql is None:
            raise ValueError(validation.error or "Invalid SQL")

        with self.engine.connect() as conn:
            result = conn.execute(text(validation.sql))
            rows = [dict(row._mapping) for row in result.fetchall()]
        return validation.sql, rows
