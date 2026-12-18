"""Route user questions to the EnergyOps-AI specialist agents."""

import re

from pydantic import BaseModel

from backend.app.agents.prompts import ROUTER_SYSTEM_PROMPT, ROUTER_USER_PROMPT_TEMPLATE
from backend.app.llm import LLMClient


class RouteDecision(BaseModel):
    """Normalized routing decision returned by the supervisor."""

    intent: str
    selected_agents: list[str]
    reasoning_summary: str


# Keyword fallback, used when the LLM router is off or fails. Terms are matched as whole words
# (see _has), so "hors" no longer fires inside "hors ligne" and "web" not inside "webhook".
# The question's form decides between documentation and data: a procedure question that
# mentions a batch or a pump is still documentation; SQL needs a request for data values.
DOC_CUES = {
    "procédure",
    "procedure",
    "que signifie",
    "signifie",
    "signification",
    "que faire",
    "comment",
    "explique",
    "qu'est-ce",
    "délai de réponse",
    "sop",
    "manuel",
    "manual",
    "dépannage",
    "escalade",
}
DOC_TOPICS = {"code", r"rc-\d+", "terminal", "offline", "hors ligne"}
DATA_ASKS = {
    "liste",
    "montre",
    "affiche",
    "combien",
    "nombre",
    "quels",
    "quelles",
    "y a-t-il",
    "trace",
    "depuis quand",
    "statut",
}
DATA_ENTITIES = {
    "station",
    "stations",
    "site",
    "sites",
    "transaction",
    "transactions",
    "vente",
    "ventes",
    "carburant",
    "litre",
    "litres",
    "version",
    "heartbeat",
    "incident",
    "incidents",
    "ticket",
    "tickets",
    "sla",
    "intervention",
    "interventions",
    "pompe",
    "pompes",
    "alerte",
    "alertes",
    "terminaux",
    "refus",
    "refusées",
    "settlement",
    "batch",
    "batches",
}
ANALYSIS_TERMS = {
    "par station",
    "par site",
    "par région",
    "par region",
    "par équipe",
    "par equipe",
    "répartition",
    "repartition",
    "évolution",
    "evolution",
    "compare",
    "comparaison",
    "taux",
    "hausse",
    "anormale",
    "tendance",
    "volume",
    "performance",
    "kpi",
    "hors sla",
    "diagramme",
    "graphique",
    "courbe",
    "plot",
    "visualise",
    "visualiser",
}
WEB_TERMS = {"internet", "web", "actualité", "actualités", "actualite", "actualites", "latest"}
ALLOWED_AGENTS = ("rag", "sql", "analysis", "web")


def _route_with_llm(
    query: str,
    llm_client: LLMClient,
    web_search_enabled: bool,
) -> RouteDecision | None:
    """Ask the configured LLM to choose the specialist agents for a query."""
    user_prompt = ROUTER_USER_PROMPT_TEMPLATE.format(
        web_search_enabled=str(web_search_enabled).lower(),
        question=query,
    )
    payload = llm_client.chat_json(ROUTER_SYSTEM_PROMPT, user_prompt)
    if not payload:
        return None
    selected = [
        agent
        for agent in payload.get("selected_agents", [])
        if agent in ALLOWED_AGENTS and (agent != "web" or web_search_enabled)
    ]
    if not selected:
        return None
    return RouteDecision(
        intent=str(payload.get("intent") or ("multi_agent" if len(selected) > 1 else selected[0])),
        selected_agents=selected,
        reasoning_summary=str(payload.get("reasoning_summary") or "Selected by LLM supervisor."),
    )


def _has(text: str, terms: set[str]) -> bool:
    """Whether any term occurs as whole words (terms may be regex fragments, e.g. rc-\\d+)."""
    return any(re.search(rf"(?<!\w){term}(?!\w)", text) for term in terms)


def route_query(
    query: str,
    llm_client: LLMClient | None = None,
    llm_router_enabled: bool = False,
    web_search_enabled: bool = False,
) -> RouteDecision:
    """Route a user query using the LLM supervisor or deterministic local fallback."""
    if llm_router_enabled and llm_client and llm_client.available:
        decision = _route_with_llm(query, llm_client, web_search_enabled)
        if decision:
            return decision

    q = query.lower()
    if _has(q, WEB_TERMS):
        if not web_search_enabled:
            return RouteDecision(
                intent="web_unavailable",
                selected_agents=["rag"],
                reasoning_summary=(
                    "Web search was requested but is disabled, so documentation fallback was "
                    "selected."
                ),
            )
        # An explicit request for external sources: words like "carburant" are its topic,
        # not a request for internal data.
        return RouteDecision(
            intent="web",
            selected_agents=["web"],
            reasoning_summary="Explicit request for external or recent information.",
        )

    doc_question = _has(q, DOC_CUES)
    data_ask = _has(q, DATA_ASKS)
    analysis = _has(q, ANALYSIS_TERMS)
    selected: list[str] = []
    if doc_question or (_has(q, DOC_TOPICS) and not data_ask and not analysis):
        selected.append("rag")
    # The analysis agent aggregates SQL data, so it always comes with sql.
    if analysis or (_has(q, DATA_ENTITIES) and (data_ask or not doc_question)):
        selected.append("sql")
    if analysis:
        selected.append("analysis")
    if not selected:
        selected = ["rag"]

    intent = "multi_agent" if len(selected) > 1 else selected[0]
    return RouteDecision(
        intent=intent,
        selected_agents=selected,
        reasoning_summary=f"Selected {', '.join(selected)} based on query keywords.",
    )
