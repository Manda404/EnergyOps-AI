"""Turn LangGraph `astream_events` into the console's normalized SSE events.

Event shapes (see frontend/lib/types.ts): node_start, node_end, route, token, artifact,
warn, done, error. Node names are the LangGraph node keys from graph.py.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator, Callable
from typing import Any

from fastapi.encoders import jsonable_encoder

AGENT_NODES = ("supervisor", "rag", "sql", "analysis", "web", "synthesis")
ROUTABLE = ("rag", "sql", "analysis", "web")
PREVIEW_CHARS = 160
ARTIFACT_ROWS = 50
TOKEN_WORDS = 4


def _now_ms() -> float:
    return time.time() * 1000


def _preview(text: Any) -> str | None:
    if text is None:
        return None
    text = " ".join(str(text).split())
    return text if len(text) <= PREVIEW_CHARS else f"{text[: PREVIEW_CHARS - 1]}…"


def _summary(node: str, state: dict[str, Any]) -> str:
    if node == "supervisor":
        return f"intent = {state.get('intent', 'unknown')}"
    if node == "rag":
        docs = state.get("retrieved_documents") or []
        files = {getattr(doc, "filename", None) for doc in docs}
        return f"{len(docs)} passages, {len(files)} documents"
    if node == "sql":
        return f"{len(state.get('sql_results') or [])} lignes"
    if node == "analysis":
        analysis = state.get("analysis_results") or {}
        return analysis.get("summary") or f"{len(analysis.get('rows') or [])} lignes"
    if node == "web":
        return f"{len((state.get('web_results') or {}).get('results') or [])} résultats"
    return "réponse rédigée"


def _output_preview(node: str, state: dict[str, Any]) -> str | None:
    if node == "supervisor":
        return _preview(f"agents = {', '.join(state.get('selected_agents') or []) or 'aucun'}")
    if node == "rag":
        docs = state.get("retrieved_documents") or []
        return _preview(", ".join(f"{doc.filename} ({doc.score})" for doc in docs[:3]))
    if node == "sql":
        return _preview(state.get("sql_query"))
    if node == "web":
        return _preview((state.get("web_results") or {}).get("summary"))
    if node == "synthesis":
        return _preview(state.get("final_answer"))
    return None


def _artifacts(node: str, state: dict[str, Any]) -> list[dict[str, Any]]:
    if node == "rag" and state.get("retrieved_documents"):
        items = [
            {
                "title": doc.title or doc.filename,
                "page": doc.page,
                "score": doc.score,
                "excerpt": _preview(doc.text),
            }
            for doc in state["retrieved_documents"]
        ]
        return [{"kind": "sources", "data": {"origin": "rag", "items": items}}]
    if node == "sql" and state.get("sql_query"):
        rows = state.get("sql_results") or []
        data = {"query": state["sql_query"], "rows": rows[:ARTIFACT_ROWS], "row_count": len(rows)}
        return [{"kind": "sql", "data": data}]
    if node == "analysis" and (state.get("analysis_results") or {}).get("rows"):
        analysis = state["analysis_results"]
        data = {
            "summary": analysis.get("summary"),
            "rows": analysis["rows"][:ARTIFACT_ROWS],
            "chart": analysis.get("chart"),
        }
        return [{"kind": "chart", "data": data}]
    if node == "web" and (state.get("web_results") or {}).get("results"):
        items = [
            {
                "title": r.get("title") or r.get("url") or "Source web",
                "url": r.get("url"),
                "score": r.get("score"),
            }
            for r in state["web_results"]["results"]
        ]
        return [{"kind": "sources", "data": {"origin": "web", "items": items}}]
    return []


async def normalize_events(
    raw_events: AsyncIterator[dict[str, Any]],
    final_state: dict[str, Any],
    now: Callable[[], float] = _now_ms,
    token_delay_s: float = 0.012,
) -> AsyncIterator[dict[str, Any]]:
    """Yield console events for one graph run; `final_state` is filled with the graph output."""
    started: dict[str, float] = {}
    seen_errors = 0

    def node_event(kind: str, node: str, **extra: Any) -> dict[str, Any]:
        return {"type": kind, "node": node, "ts": now(), **extra}

    yield node_event("node_start", "__start__")
    yield node_event("node_end", "__start__", duration_ms=0, summary="question reçue")

    async for event in raw_events:
        node = event.get("name")
        if node not in AGENT_NODES or event.get("metadata", {}).get("langgraph_node") != node:
            continue
        data = event.get("data", {})

        if event["event"] == "on_chain_start":
            started[node] = now()
            state_in = data.get("input") or {}
            yield node_event("node_start", node, input_preview=_preview(state_in.get("user_query")))
            continue
        if event["event"] != "on_chain_end":
            continue

        state = data.get("output") or {}
        errors = list(state.get("errors") or [])
        new_errors, seen_errors = errors[seen_errors:], len(errors)

        if node == "synthesis":
            final_state.update(state)
            # shortcut: LLMClient returns the whole answer at once, so it is chunked here after
            # the fact; switch to real token streaming once the client exposes a streaming call.
            words = (state.get("final_answer") or "").split(" ")
            for i in range(0, len(words), TOKEN_WORDS):
                chunk = " ".join(words[i : i + TOKEN_WORDS])
                yield {
                    "type": "token",
                    "text": chunk + (" " if i + TOKEN_WORDS < len(words) else ""),
                }
                await asyncio.sleep(token_delay_s)

        yield jsonable_encoder(
            node_event(
                "node_end",
                node,
                duration_ms=round(now() - started.pop(node, now())),
                tokens=None,  # the LLM client does not report token usage yet
                status="error" if new_errors else "ok",
                summary=f"erreur : {_preview(new_errors[0])}"
                if new_errors
                else _summary(node, state),
                output_preview=_output_preview(node, state),
            )
        )
        for message in new_errors:
            yield {"type": "warn", "ts": now(), "message": message}
        if node == "supervisor":
            agents = [a for a in state.get("selected_agents") or [] if a in ROUTABLE]
            yield {
                "type": "route",
                "ts": now(),
                "intent": state.get("intent", "unknown"),
                "agents": agents,
                "scores": None,
            }
        for artifact in _artifacts(node, state):
            yield jsonable_encoder({"type": "artifact", **artifact})

    yield node_event("node_start", "__end__")
    yield node_event("node_end", "__end__", duration_ms=0, summary="fin")
