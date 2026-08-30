from backend.app.agents.router import route_query


def test_routes_documentation_question_to_rag():
    decision = route_query("Que signifie le code RC-51 ?")
    assert "rag" in decision.selected_agents


def test_routes_decline_rate_to_sql_and_analysis():
    decision = route_query("Quel est le taux de transactions refusées aujourd'hui ?")
    assert "sql" in decision.selected_agents
    assert "analysis" in decision.selected_agents


def test_routes_incidents_by_station_to_sql_and_analysis():
    decision = route_query("Montre le nombre d'incidents par station en France")
    assert "sql" in decision.selected_agents
    assert "analysis" in decision.selected_agents


def test_routes_sales_by_region_to_sql_and_analysis():
    decision = route_query("Montre les ventes carburant par région")
    assert "sql" in decision.selected_agents
    assert "analysis" in decision.selected_agents


def test_routes_overdue_sla_tickets_to_sql_and_analysis():
    decision = route_query("Quels tickets support sont hors SLA ?")
    assert "sql" in decision.selected_agents
    assert "analysis" in decision.selected_agents


def test_routes_field_interventions_to_sql_and_analysis():
    decision = route_query("Montre les interventions terrain ouvertes par équipe")
    assert "sql" in decision.selected_agents
    assert "analysis" in decision.selected_agents


def test_routes_recent_external_question_to_web_when_enabled():
    decision = route_query("Cherche sur internet les actualités récentes de TotalEnergies")
    assert decision.selected_agents == ["rag"]

    enabled_decision = route_query(
        "Cherche sur internet les actualités récentes de TotalEnergies",
        web_search_enabled=True,
    )
    assert "web" in enabled_decision.selected_agents
