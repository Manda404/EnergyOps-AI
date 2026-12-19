import asyncio
import json
from typing import TypedDict

from fastapi.testclient import TestClient
from langgraph.graph import END, StateGraph

from backend.app.agents.stream import normalize_events
from backend.app.api import routes
from backend.app.api.dependencies import (
    get_cached_engine,
    get_conversation_service,
    get_metrics_service,
    get_vector_store,
)
from backend.app.main import app
from backend.app.schemas.chat import RetrievedDocument


class State(TypedDict, total=False):
    user_query: str
    intent: str
    selected_agents: list[str]
    retrieved_documents: list[RetrievedDocument]
    sql_query: str
    sql_results: list[dict]
    final_answer: str
    errors: list[str]


def _graph(sql_fails: bool = False):
    """A real LangGraph with the production node names, so event shapes are the real ones."""

    def supervisor(state):
        return {**state, "intent": "mixed", "selected_agents": ["rag", "sql"]}

    def rag(state):
        doc = RetrievedDocument(
            document_id="d1",
            filename="codes.txt",
            title="Codes",
            page=1,
            chunk_id="d1-1-0",
            source="codes.txt",
            text="RC-51 means insufficient funds.",
            score=0.9,
        )
        return {**state, "retrieved_documents": [doc]}

    def sql(state):
        if sql_fails:
            return {**state, "errors": [*state.get("errors", []), "SQL indisponible: timeout"]}
        return {**state, "sql_query": "SELECT 1", "sql_results": [{"n": 1}, {"n": 2}]}

    def synthesis(state):
        return {**state, "final_answer": "RC-51 signifie fonds insuffisants pour ce paiement."}

    workflow = StateGraph(State)
    for name, fn in [
        ("supervisor", supervisor),
        ("rag", rag),
        ("sql", sql),
        ("synthesis", synthesis),
    ]:
        workflow.add_node(name, fn)
    workflow.set_entry_point("supervisor")
    workflow.add_edge("supervisor", "rag")
    workflow.add_edge("rag", "sql")
    workflow.add_edge("sql", "synthesis")
    workflow.add_edge("synthesis", END)
    return workflow.compile()


def _collect(sql_fails: bool = False):
    async def run():
        final: dict = {}
        raw = _graph(sql_fails).astream_events(
            {"user_query": "RC-51 ?", "errors": []}, version="v2"
        )
        events = [event async for event in normalize_events(raw, final, token_delay_s=0)]
        return events, final

    return asyncio.run(run())


def test_stream_emits_nodes_in_order_with_route_artifacts_and_tokens():
    events, final = _collect()

    starts = [e["node"] for e in events if e["type"] == "node_start"]
    assert starts == ["__start__", "supervisor", "rag", "sql", "synthesis", "__end__"]
    route = next(e for e in events if e["type"] == "route")
    assert route["intent"] == "mixed"
    assert route["agents"] == ["rag", "sql"]
    kinds = [e["kind"] for e in events if e["type"] == "artifact"]
    assert kinds == ["sources", "sql"]
    sql_end = next(e for e in events if e["type"] == "node_end" and e["node"] == "sql")
    assert sql_end["summary"] == "2 lignes"
    assert sql_end["status"] == "ok"
    assert isinstance(sql_end["duration_ms"], int)
    answer = "".join(e["text"] for e in events if e["type"] == "token")
    assert answer == "RC-51 signifie fonds insuffisants pour ce paiement."
    synthesis_end = events.index(
        next(e for e in events if e["type"] == "node_end" and e["node"] == "synthesis")
    )
    assert all(i < synthesis_end for i, e in enumerate(events) if e["type"] == "token")
    assert final["final_answer"] == answer
    json.dumps(events)  # every event must be JSON-serializable for SSE


def test_stream_marks_failed_agent_and_warns_once():
    events, _ = _collect(sql_fails=True)

    sql_end = next(e for e in events if e["type"] == "node_end" and e["node"] == "sql")
    assert sql_end["status"] == "error"
    assert sql_end["summary"].startswith("erreur : SQL indisponible")
    warnings = [e for e in events if e["type"] == "warn"]
    assert [w["message"] for w in warnings] == ["SQL indisponible: timeout"]
    synthesis_end = next(e for e in events if e["type"] == "node_end" and e["node"] == "synthesis")
    assert synthesis_end["status"] == "ok"  # the earlier error is not reported again


class _FakeGraph:
    def __init__(self, *_args):
        pass

    def astream_events(self, query, conversation_id):
        return _graph().astream_events({"user_query": query, "errors": []}, version="v2")


class _Recorder:
    def __init__(self):
        self.messages = []
        self.completions = []

    def create_id(self):
        return "conv-1"

    def add_message(self, conversation_id, role, content, metadata=None):
        self.messages.append((conversation_id, role, content))

    def record_chat_completion(self, **kwargs):
        self.completions.append(kwargs)


def test_stream_endpoint_sends_sse_and_persists_the_conversation(monkeypatch):
    recorder = _Recorder()
    monkeypatch.setattr(routes, "EnergyOpsGraph", _FakeGraph)
    app.dependency_overrides.update(
        {
            get_cached_engine: lambda: None,
            get_vector_store: lambda: None,
            get_conversation_service: lambda: recorder,
            get_metrics_service: lambda: recorder,
        }
    )
    try:
        with TestClient(app) as client:
            response = client.post("/api/v1/chat/stream", json={"message": "RC-51 ?"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = [
        json.loads(line[6:]) for line in response.text.split("\n\n") if line.startswith("data: ")
    ]
    assert events[0]["type"] == "run_start"
    assert events[0]["conversation_id"] == "conv-1"
    assert events[-1]["type"] == "done"
    assert [m[1] for m in recorder.messages] == ["user", "assistant"]
    assert recorder.completions[0]["selected_agents"] == ["rag", "sql"]


def test_synthesis_receives_sql_rows_not_only_their_count():
    """The synthesis LLM must see the SQL rows, or it cannot answer status questions."""
    from datetime import datetime
    from unittest.mock import MagicMock

    from backend.app.agents.graph import EnergyOpsGraph

    graph = EnergyOpsGraph.__new__(EnergyOpsGraph)
    graph.settings = MagicMock(llm_synthesis_enabled=True)
    graph.llm_client = MagicMock()
    graph.llm_client.chat.return_value = "ok"
    rows = [{"station_id": 4005, "status": "declined", "at": datetime(2026, 8, 30)}] * 25
    graph._synthesis({"user_query": "q", "sql_query": "SELECT 1", "sql_results": rows})

    prompt = graph.llm_client.chat.call_args.args[1]
    assert '"status": "declined"' in prompt and "SELECT 1" in prompt
    assert "(+5 ligne(s) non montrée(s))" in prompt
