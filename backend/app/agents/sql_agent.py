"""Controlled LangChain Text-to-SQL agent for EnergyOps-AI."""

import re
from typing import Any

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from backend.app.agents.sql_catalog import SQL_SCHEMA_CONTEXT
from backend.app.llm import LLMClient
from backend.app.security.sql_validator import validate_readonly_sql
from backend.app.services.sql_service import SQLService

TEXT_TO_SQL_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Tu es l'agent SQL EnergyOps-AI. Ta seule sortie doit etre une requete "
            "PostgreSQL SELECT valide. N'ecris aucun commentaire, aucun markdown et aucune "
            "explication. Utilise uniquement les tables autorisees du schema fourni. "
            "Ajoute des jointures explicites vers stations quand la question mentionne "
            "station, ville, departement ou region. Agrege les donnees quand la question "
            "demande un nombre, un total, un taux, une repartition, une comparaison ou un "
            "graphique.",
        ),
        (
            "human",
            "{schema_context}\n\nQuestion utilisateur:\n{question}\n\nSQL SELECT:",
        ),
    ]
)

REPAIR_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "Corrige une requete SQL PostgreSQL pour EnergyOps-AI. Retourne uniquement une "
            "requete SELECT read-only valide. Ne retourne aucun markdown.",
        ),
        (
            "human",
            "{schema_context}\n\nQuestion utilisateur:\n{question}\n\nSQL refuse:\n{sql}\n\n"
            "Erreur de validation:\n{error}\n\nSQL SELECT corrige:",
        ),
    ]
)


class SQLGenerationError(RuntimeError):
    """Raised when the Text-to-SQL agent cannot produce a safe executable query."""


def extract_sql_from_text(text: str) -> str | None:
    """Extract the first SELECT statement from a raw LLM response."""
    stripped = text.strip()
    fenced = re.search(r"```(?:sql)?\s*(.*?)```", stripped, flags=re.IGNORECASE | re.DOTALL)
    if fenced:
        stripped = fenced.group(1).strip()
    match = re.search(r"\bSELECT\b.*", stripped, flags=re.IGNORECASE | re.DOTALL)
    return match.group(0).strip().rstrip(";") if match else None


class SQLAgent:
    """Generate, validate, repair and execute read-only SQL from user questions."""

    def __init__(
        self,
        sql_service: SQLService,
        llm_client: LLMClient | None = None,
        chat_model: Any | None = None,
    ):
        """Create an agent with a database service and a LangChain-compatible chat model."""
        self.sql_service = sql_service
        self.llm_client = llm_client
        self.chat_model = chat_model

    def run(self, question: str) -> tuple[str, list[dict]]:
        """Generate a controlled SQL query for ``question`` and execute it read-only."""
        sql = self.build_sql(question)
        return self.sql_service.execute_readonly(sql)

    def build_sql(self, question: str) -> str:
        """Build and validate SQL, with one repair attempt when validation fails."""
        if not self.sql_service.settings.sql_text_to_sql_enabled:
            raise SQLGenerationError(
                "Text-to-SQL is disabled. Set sql.text_to_sql_enabled=true "
                "in config/settings.yaml to use the SQL agent."
            )

        sql = self._generate_sql(TEXT_TO_SQL_PROMPT, {"question": question})
        validation = validate_readonly_sql(sql, self.sql_service.settings.sql_default_limit)
        if validation.valid and validation.sql:
            return sql

        repaired_sql = self._generate_sql(
            REPAIR_PROMPT,
            {
                "question": question,
                "sql": sql or "<empty>",
                "error": validation.error or "Unknown validation error.",
            },
        )
        repaired = validate_readonly_sql(
            repaired_sql,
            self.sql_service.settings.sql_default_limit,
        )
        if repaired.valid and repaired.sql:
            return repaired_sql

        raise SQLGenerationError(repaired.error or validation.error or "Invalid generated SQL.")

    def _generate_sql(self, prompt: ChatPromptTemplate, values: dict[str, str]) -> str:
        """Invoke the LangChain generation chain and return the extracted SQL."""
        model = self._get_chat_model()
        if model is None:
            raise SQLGenerationError(
                "Text-to-SQL requires a configured LangChain chat model. "
                "Set an LLM provider and API key for EnergyOps-AI."
            )

        chain = prompt | model | StrOutputParser()
        raw = chain.invoke({"schema_context": SQL_SCHEMA_CONTEXT, **values})
        sql = extract_sql_from_text(raw) or raw.strip().rstrip(";")
        if not sql:
            raise SQLGenerationError("The LLM did not return a SQL statement.")
        return sql

    def _get_chat_model(self) -> Any | None:
        """Return the injected test model or the configured provider's LangChain model."""
        if self.chat_model is not None:
            return self.chat_model
        if self.llm_client is None:
            return None
        return self.llm_client.as_langchain_chat_model()
