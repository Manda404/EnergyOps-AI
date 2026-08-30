"""Route user questions to the EnergyOps-AI specialist agents."""

from pydantic import BaseModel

from backend.app.llm import LLMClient


class RouteDecision(BaseModel):
    """Normalized routing decision returned by the supervisor."""

    intent: str
    selected_agents: list[str]
    reasoning_summary: str


DOCUMENTATION_TERMS = {
    "procedure",
    "procédure",
    "sop",
    "manuel",
    "manual",
    "code",
    "rc-",
    "terminal",
    "offline",
    "hors ligne",
    "dépannage",
}
SQL_TERMS = {
    "statut",
    "station",
    "stations",
    "site",
    "sites",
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
    "technicien",
    "terrain",
    "pompe",
    "pompes",
    "alerte",
    "alert",
    "settlement",
    "batch",
    "région",
    "region",
    "dernières",
}
ANALYSIS_TERMS = {
    "nombre",
    "combien",
    "par station",
    "par site",
    "par région",
    "par region",
    "region",
    "région",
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
    "sla",
    "hors",
    "intervention",
    "interventions",
    "équipe",
    "equipe",
    "diagramme",
    "graphique",
    "courbe",
    "plot",
    "visualise",
    "visualiser",
}
WEB_TERMS = {
    "internet",
    "web",
    "actualité",
    "actualite",
    "latest",
    "récent",
    "recent",
}
ALLOWED_AGENTS = ("rag", "sql", "analysis", "web")


def _route_with_llm(
    query: str,
    llm_client: LLMClient,
    web_search_enabled: bool,
) -> RouteDecision | None:
    """Ask the configured LLM to choose the specialist agents for a query."""
    system = (
        "Tu es le superviseur principal du projet EnergyOps-AI. "
        "Classe la requête utilisateur vers les agents nécessaires. "
        "Agents disponibles: rag=documentation/procédures/codes erreur; "
        "sql=données PostgreSQL opérationnelles; analysis=KPI, tendances, comparaisons; "
        "web=recherche internet uniquement si une information externe ou récente est demandée. "
        "Réponds uniquement en JSON avec: intent, selected_agents, reasoning_summary."
    )
    payload = llm_client.chat_json(system, query)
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
    selected: list[str] = []
    asks_for_web = any(term in q for term in WEB_TERMS)
    if asks_for_web and not web_search_enabled:
        return RouteDecision(
            intent="web_unavailable",
            selected_agents=["rag"],
            reasoning_summary=(
                "Web search was requested but is disabled, so documentation fallback was selected."
            ),
        )
    if any(term in q for term in DOCUMENTATION_TERMS):
        selected.append("rag")
    if any(term in q for term in SQL_TERMS):
        selected.append("sql")
    if any(term in q for term in ANALYSIS_TERMS):
        selected.append("analysis")
    if web_search_enabled and asks_for_web:
        selected.append("web")

    if not selected:
        selected = ["rag"]

    intent = "multi_agent" if len(selected) > 1 else selected[0]
    return RouteDecision(
        intent=intent,
        selected_agents=selected,
        reasoning_summary=f"Selected {', '.join(selected)} based on query keywords.",
    )
