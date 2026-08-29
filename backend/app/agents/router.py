from pydantic import BaseModel


class RouteDecision(BaseModel):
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
    "transactions",
    "version",
    "heartbeat",
    "incident",
    "région",
    "region",
    "dernières",
}
ANALYSIS_TERMS = {
    "évolution",
    "evolution",
    "compare",
    "taux",
    "hausse",
    "anormale",
    "tendance",
    "volume",
    "performance",
    "kpi",
}


def route_query(query: str) -> RouteDecision:
    q = query.lower()
    selected: list[str] = []
    if any(term in q for term in DOCUMENTATION_TERMS):
        selected.append("rag")
    if any(term in q for term in SQL_TERMS):
        selected.append("sql")
    if any(term in q for term in ANALYSIS_TERMS):
        selected.append("analysis")

    if not selected:
        selected = ["rag"]

    intent = "multi_agent" if len(selected) > 1 else selected[0]
    return RouteDecision(
        intent=intent,
        selected_agents=selected,
        reasoning_summary=f"Selected {', '.join(selected)} based on query keywords.",
    )

