from backend.app.agents.router import route_query


def test_routes_documentation_question_to_rag():
    decision = route_query("Que signifie le code RC-51 ?")
    assert "rag" in decision.selected_agents


def test_routes_decline_rate_to_sql_and_analysis():
    decision = route_query("Quel est le taux de transactions refusées aujourd'hui ?")
    assert "sql" in decision.selected_agents
    assert "analysis" in decision.selected_agents

