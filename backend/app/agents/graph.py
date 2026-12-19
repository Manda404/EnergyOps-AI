"""LangGraph orchestration for the EnergyOps-AI multi-agent workflow."""

import json

from langgraph.graph import END, StateGraph
from sqlalchemy.engine import Engine

from backend.app.agents.analysis_agent import AnalysisAgent
from backend.app.agents.prompts import SYNTHESIS_SYSTEM_PROMPT, SYNTHESIS_USER_PROMPT_TEMPLATE
from backend.app.agents.rag_agent import RAGAgent
from backend.app.agents.router import route_query
from backend.app.agents.sql_agent import SQLAgent
from backend.app.agents.state import AgentState
from backend.app.agents.web_search_agent import WebSearchAgent
from backend.app.analysis.tools import AnalysisService
from backend.app.core.settings import get_settings
from backend.app.llm import LLMClient
from backend.app.observability.langsmith import LangSmithObservability
from backend.app.rag.vector_store import HybridRAGRetriever
from backend.app.services.sql_service import SQLService
from backend.app.services.web_search_service import WebSearchService


class EnergyOpsGraph:
    """Coordinate supervisor, RAG, SQL, analysis, web and synthesis nodes."""

    def __init__(self, engine: Engine, vector_store: HybridRAGRetriever):
        """Create agents and compile the LangGraph workflow."""
        self.settings = get_settings()
        self.llm_client = LLMClient(self.settings)
        self.langsmith = LangSmithObservability(self.settings)
        self.rag_agent = RAGAgent(vector_store, self.llm_client)
        self.sql_agent = SQLAgent(SQLService(engine), self.llm_client)
        self.analysis_agent = AnalysisAgent(AnalysisService(engine))
        self.web_search_agent = WebSearchAgent(WebSearchService(self.settings))
        self.graph = self._build()

    def invoke(self, query: str, conversation_id: str) -> AgentState:
        """Run the graph for one user query and return the final state."""
        initial, config = self._prepare(query, conversation_id)
        return self.graph.invoke(initial, config=config)

    def astream_events(self, query: str, conversation_id: str):
        """Stream LangGraph v2 events for one query (consumed by agents/stream.py)."""
        initial, config = self._prepare(query, conversation_id)
        return self.graph.astream_events(initial, config=config, version="v2")

    def _prepare(self, query: str, conversation_id: str):
        """Build the initial state and the LangSmith-traced runnable config."""
        initial: AgentState = {
            "user_query": query,
            "conversation_id": conversation_id,
            "selected_agents": [],
            "retrieved_documents": [],
            "sql_results": [],
            "web_results": None,
            "citations": [],
            "errors": [],
        }
        trace_context = self.langsmith.build_trace_context(
            conversation_id=conversation_id,
            user_query=query,
        )
        return initial, trace_context.as_runnable_config("energyops-ai-chat")

    def _build(self):
        """Build the conditional LangGraph state machine."""
        workflow = StateGraph(AgentState)
        workflow.add_node("supervisor", self._supervisor)
        workflow.add_node("rag", self._rag)
        workflow.add_node("sql", self._sql)
        workflow.add_node("analysis", self._analysis)
        workflow.add_node("web", self._web)
        workflow.add_node("synthesis", self._synthesis)
        workflow.set_entry_point("supervisor")
        workflow.add_conditional_edges(
            "supervisor",
            self._next_after_supervisor,
            {
                "rag": "rag",
                "sql": "sql",
                "analysis": "analysis",
                "web": "web",
                "synthesis": "synthesis",
            },
        )
        workflow.add_conditional_edges(
            "rag",
            self._next_after_rag,
            {"sql": "sql", "analysis": "analysis", "web": "web", "synthesis": "synthesis"},
        )
        workflow.add_conditional_edges(
            "sql",
            self._next_after_sql,
            {"analysis": "analysis", "web": "web", "synthesis": "synthesis"},
        )
        workflow.add_conditional_edges(
            "analysis",
            self._next_after_analysis,
            {"web": "web", "synthesis": "synthesis"},
        )
        workflow.add_edge("web", "synthesis")
        workflow.add_edge("synthesis", END)
        return workflow.compile()

    def _supervisor(self, state: AgentState) -> AgentState:
        """Select the specialist agents needed for the current query."""
        decision = route_query(
            state["user_query"],
            self.llm_client,
            self.settings.llm_router_enabled,
            self.settings.web_search_enabled,
        )
        state["intent"] = decision.intent
        state["selected_agents"] = decision.selected_agents
        return state

    def _rag(self, state: AgentState) -> AgentState:
        """Run documentation retrieval and citation generation."""
        try:
            answer, docs, citations = self.rag_agent.run(state["user_query"])
            state["retrieved_documents"] = docs
            state["citations"] = citations
            state["rag_answer"] = answer
        except Exception as exc:  # noqa: BLE001
            state.setdefault("errors", []).append(self._format_agent_error("RAG", exc))
        return state

    def _sql(self, state: AgentState) -> AgentState:
        """Run Text-to-SQL generation and read-only database execution."""
        try:
            sql, rows = self.sql_agent.run(state["user_query"])
            state["sql_query"] = sql
            state["sql_results"] = rows
        except Exception as exc:  # noqa: BLE001
            state.setdefault("errors", []).append(self._format_agent_error("SQL", exc))
        return state

    def _analysis(self, state: AgentState) -> AgentState:
        """Run controlled Pandas analyses for visualizable metrics."""
        try:
            state["analysis_results"] = self.analysis_agent.run(state["user_query"])
        except Exception as exc:  # noqa: BLE001
            state.setdefault("errors", []).append(self._format_agent_error("Analysis", exc))
        return state

    def _web(self, state: AgentState) -> AgentState:
        """Run the public web-search specialist."""
        try:
            state["web_results"] = self.web_search_agent.run(state["user_query"])
        except Exception as exc:  # noqa: BLE001
            state.setdefault("errors", []).append(self._format_agent_error("Web", exc))
        return state

    def _synthesis(self, state: AgentState) -> AgentState:
        """Combine specialist outputs into the final assistant answer."""
        parts = []
        if state.get("rag_answer"):
            parts.append(f"Documentation:\n{state['rag_answer']}")
        if state.get("sql_results"):
            rows = state["sql_results"]
            parts.append(
                f"Données SQL ({len(rows)} ligne(s), requête : {state.get('sql_query')}):\n"
                f"{_rows_json(rows)}"
            )
        if state.get("analysis_results"):
            analysis = state["analysis_results"]
            parts.append(
                f"Analyse: {analysis.get('summary')}\n{_rows_json(analysis.get('rows') or [])}"
            )
        if state.get("web_results"):
            parts.append(f"Recherche web: {state['web_results'].get('summary')}")
        if not parts:
            parts.append("Je n'ai pas trouvé assez d'éléments pour répondre de façon fiable.")
        draft = "\n\n".join(parts)
        if self.settings.llm_synthesis_enabled:
            errors = "\n".join(f"- {error}" for error in state.get("errors", []))
            synthesized = self.llm_client.chat(
                SYNTHESIS_SYSTEM_PROMPT,
                SYNTHESIS_USER_PROMPT_TEMPLATE.format(
                    question=state["user_query"],
                    selected_agents=", ".join(state.get("selected_agents", [])) or "aucun",
                    agent_results=draft,
                    errors=errors or "Aucune limite signalée.",
                ),
            )
            if synthesized:
                draft = synthesized
        state["final_answer"] = draft
        return state

    @staticmethod
    def _format_agent_error(agent_name: str, exc: Exception) -> str:
        """Return a short user-facing error without leaking low-level stack details."""
        detail = str(exc)
        if "api-inference.huggingface.co" in detail or "NameResolutionError" in detail:
            return (
                f"{agent_name} temporairement indisponible: le provider Hugging Face "
                "n'est pas joignable depuis cette machine."
            )
        return f"{agent_name} temporairement indisponible: {detail}"

    def _next_after_supervisor(self, state: AgentState) -> str:
        """Choose the first specialist node after supervision."""
        for agent in ("rag", "sql", "analysis", "web"):
            if agent in state.get("selected_agents", []):
                return agent
        return "synthesis"

    def _next_after_rag(self, state: AgentState) -> str:
        """Choose the next node after documentation retrieval."""
        selected = state.get("selected_agents", [])
        if "sql" in selected:
            return "sql"
        if "analysis" in selected:
            return "analysis"
        if "web" in selected:
            return "web"
        return "synthesis"

    def _next_after_sql(self, state: AgentState) -> str:
        """Choose the next node after SQL execution."""
        selected = state.get("selected_agents", [])
        if "analysis" in selected:
            return "analysis"
        if "web" in selected:
            return "web"
        return "synthesis"

    def _next_after_analysis(self, state: AgentState) -> str:
        """Choose whether to run web search after analysis."""
        return "web" if "web" in state.get("selected_agents", []) else "synthesis"


SYNTHESIS_MAX_ROWS = 20


def _rows_json(rows: list[dict]) -> str:
    """Serialize result rows for the synthesis prompt, capped to keep the prompt small."""
    shown = json.dumps(rows[:SYNTHESIS_MAX_ROWS], ensure_ascii=False, default=str)
    hidden = len(rows) - SYNTHESIS_MAX_ROWS
    return shown + (f"\n(+{hidden} ligne(s) non montrée(s))" if hidden > 0 else "")
