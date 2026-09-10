"""Smoke-test the EnergyOps-AI chat endpoint in-process or through a live server."""

from __future__ import annotations

import argparse
import os
from typing import Any

import requests


def main() -> None:
    """Parse CLI options, call the chat endpoint and print a compact result."""
    parser = argparse.ArgumentParser(description="Smoke test the EnergyOps-AI chat flow.")
    parser.add_argument(
        "--message",
        default="Que signifie le code RC-51 ?",
        help="Question to send to the chat endpoint.",
    )
    parser.add_argument(
        "--live-url",
        help="Optional running backend URL, for example http://localhost:8002.",
    )
    parser.add_argument(
        "--with-llm",
        action="store_true",
        help="Use the configured LLM provider instead of deterministic local routing/synthesis.",
    )
    parser.add_argument(
        "--with-dense-rag",
        action="store_true",
        help="Use dense embeddings during RAG retrieval. Default smoke test uses sparse retrieval.",
    )
    args = parser.parse_args()

    if not args.with_llm:
        os.environ["LLM_ROUTER_ENABLED"] = "false"
        os.environ["LLM_SYNTHESIS_ENABLED"] = "false"
    if not args.with_dense_rag:
        os.environ["RAG_SEARCH_MODE"] = "sparse"

    payload = {"message": args.message}
    result = _post_live(args.live_url, payload) if args.live_url else _post_in_process(payload)
    _print_result(result)


def _post_live(base_url: str, payload: dict[str, str]) -> dict[str, Any]:
    """Send a smoke-test payload to an already running backend."""
    response = requests.post(f"{base_url.rstrip('/')}/api/v1/chat", json=payload, timeout=60)
    response.raise_for_status()
    return response.json()


def _post_in_process(payload: dict[str, str]) -> dict[str, Any]:
    """Run the FastAPI app in-process for a dependency-light smoke test."""
    from fastapi.testclient import TestClient

    from backend.app.main import app

    client = TestClient(app)
    response = client.post("/api/v1/chat", json=payload)
    response.raise_for_status()
    return response.json()


def _print_result(result: dict[str, Any]) -> None:
    """Print the most useful fields from a chat response."""
    answer = str(result.get("answer", "")).replace("\n", " ")
    if len(answer) > 700:
        answer = answer[:700].rstrip() + "..."

    print("conversation_id:", result.get("conversation_id"))
    print("intent:", result.get("intent"))
    print("selected_agents:", ", ".join(result.get("selected_agents", [])))
    print("citations:", len(result.get("citations", [])))
    print("sql_rows:", len(result.get("sql_results", [])))
    print("errors:", result.get("errors", []))
    print("latency_ms:", result.get("latency_ms"))
    print("answer:", answer)


if __name__ == "__main__":
    main()
