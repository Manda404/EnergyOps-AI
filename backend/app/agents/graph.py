from langgraph.graph import END, StateGraph
from sqlalchemy.engine import Engine

from backend.app.agents.analysis_agent import AnalysisAgent
from backend.app.agents.rag_agent import RAGAgent
from backend.app.agents.router import route_query
from backend.app.agents.sql_agent import SQLAgent
from backend.app.agents.state import AgentState
from backend.app.analysis.tools import AnalysisService
from backend.app.rag.vector_store import LocalVectorStore
from backend.app.services.sql_service import SQLService


class EnergyOpsGraph:
    def __init__(self, engine: Engine, vector_store: LocalVectorStore):
        self.rag_agent = RAGAgent(vector_store)
        self.sql_agent = SQLAgent(SQLService(engine))
        self.analysis_agent = AnalysisAgent(AnalysisService(engine))
        self.graph = self._build()

    def invoke(self, query: str, conversation_id: str) -> AgentState:
        initial: AgentState = {
            "user_query": query,
            "conversation_id": conversation_id,
            "selected_agents": [],
            "retrieved_documents": [],
            "sql_results": [],
            "citations": [],
            "errors": [],
        }
        return self.graph.invoke(initial)

    def _build(self):
        workflow = StateGraph(AgentState)
        workflow.add_node("supervisor", self._supervisor)
        workflow.add_node("rag", self._rag)
        workflow.add_node("sql", self._sql)
        workflow.add_node("analysis", self._analysis)
        workflow.add_node("synthesis", self._synthesis)
        workflow.set_entry_point("supervisor")
        workflow.add_conditional_edges(
            "supervisor",
            self._next_after_supervisor,
            {"rag": "rag", "sql": "sql", "analysis": "analysis", "synthesis": "synthesis"},
        )
        workflow.add_conditional_edges(
            "rag",
            self._next_after_rag,
            {"sql": "sql", "analysis": "analysis", "synthesis": "synthesis"},
        )
        workflow.add_conditional_edges(
            "sql",
            self._next_after_sql,
            {"analysis": "analysis", "synthesis": "synthesis"},
        )
        workflow.add_edge("analysis", "synthesis")
        workflow.add_edge("synthesis", END)
        return workflow.compile()

    def _supervisor(self, state: AgentState) -> AgentState:
        decision = route_query(state["user_query"])
        state["intent"] = decision.intent
        state["selected_agents"] = decision.selected_agents
        return state

    def _rag(self, state: AgentState) -> AgentState:
        try:
            answer, docs, citations = self.rag_agent.run(state["user_query"])
            state["retrieved_documents"] = docs
            state["citations"] = citations
            state["rag_answer"] = answer
        except Exception as exc:  # noqa: BLE001
            state.setdefault("errors", []).append(f"RAG error: {exc}")
        return state

    def _sql(self, state: AgentState) -> AgentState:
        try:
            sql, rows = self.sql_agent.run(state["user_query"])
            state["sql_query"] = sql
            state["sql_results"] = rows
        except Exception as exc:  # noqa: BLE001
            state.setdefault("errors", []).append(f"SQL error: {exc}")
        return state

    def _analysis(self, state: AgentState) -> AgentState:
        try:
            state["analysis_results"] = self.analysis_agent.run(state["user_query"])
        except Exception as exc:  # noqa: BLE001
            state.setdefault("errors", []).append(f"Analysis error: {exc}")
        return state

    def _synthesis(self, state: AgentState) -> AgentState:
        parts = []
        if state.get("rag_answer"):
            parts.append(f"Documentation:\n{state['rag_answer']}")
        if state.get("sql_results"):
            parts.append(f"Données SQL: {len(state['sql_results'])} ligne(s) retournée(s).")
        if state.get("analysis_results"):
            parts.append(f"Analyse: {state['analysis_results'].get('summary')}")
        if not parts:
            parts.append("Je n'ai pas trouvé assez d'éléments pour répondre de façon fiable.")
        if state.get("errors"):
            parts.append("Limites rencontrées: " + " | ".join(state["errors"]))
        state["final_answer"] = "\n\n".join(parts)
        return state

    def _next_after_supervisor(self, state: AgentState) -> str:
        for agent in ("rag", "sql", "analysis"):
            if agent in state.get("selected_agents", []):
                return agent
        return "synthesis"

    def _next_after_rag(self, state: AgentState) -> str:
        selected = state.get("selected_agents", [])
        if "sql" in selected:
            return "sql"
        if "analysis" in selected:
            return "analysis"
        return "synthesis"

    def _next_after_sql(self, state: AgentState) -> str:
        return "analysis" if "analysis" in state.get("selected_agents", []) else "synthesis"
