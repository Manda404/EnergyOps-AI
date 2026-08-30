"""Prompt contract tests for the LLM-powered EnergyOps-AI agents."""

from backend.app.agents.prompts import (
    RAG_ANSWER_SYSTEM_PROMPT,
    ROUTER_SYSTEM_PROMPT,
    SYNTHESIS_SYSTEM_PROMPT,
    TEXT_TO_SQL_SYSTEM_PROMPT,
)


def test_router_prompt_enforces_json_contract():
    """The supervisor prompt should keep routing output machine-readable."""
    assert "JSON" in ROUTER_SYSTEM_PROMPT
    assert "selected_agents" in ROUTER_SYSTEM_PROMPT
    assert "rag, sql, analysis, web" in ROUTER_SYSTEM_PROMPT


def test_sql_prompt_enforces_read_only_select():
    """The SQL prompt should make destructive statements explicitly invalid."""
    assert "SELECT read-only" in TEXT_TO_SQL_SYSTEM_PROMPT
    assert "INSERT" in TEXT_TO_SQL_SYSTEM_PROMPT
    assert "DELETE" in TEXT_TO_SQL_SYSTEM_PROMPT
    assert "GROUP BY" in TEXT_TO_SQL_SYSTEM_PROMPT


def test_rag_prompt_enforces_grounded_sources():
    """The RAG prompt should forbid unsupported documentary answers."""
    assert "N'invente jamais" in RAG_ANSWER_SYSTEM_PROMPT
    assert "sources" in RAG_ANSWER_SYSTEM_PROMPT
    assert "documentation indexée" in RAG_ANSWER_SYSTEM_PROMPT


def test_synthesis_prompt_enforces_limits_and_chat_answer():
    """The final synthesis prompt should preserve limits and chat-focused output."""
    assert "N'invente aucun chiffre" in SYNTHESIS_SYSTEM_PROMPT
    assert "limite" in SYNTHESIS_SYSTEM_PROMPT
    assert "chat" in SYNTHESIS_SYSTEM_PROMPT
