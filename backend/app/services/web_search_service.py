"""HTTP clients for EnergyOps-AI internet search providers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests

from backend.app.core.settings import Settings


@dataclass(frozen=True)
class WebSearchResult:
    """One normalized result returned by an internet search provider."""

    title: str
    url: str
    snippet: str
    score: float | None = None


@dataclass(frozen=True)
class WebSearchResponse:
    """Normalized internet search response consumed by the web-search agent."""

    provider: str
    query: str
    answer: str
    results: list[WebSearchResult]


class WebSearchService:
    """Search the public web with Tavily or You.com and normalize provider payloads."""

    MAX_SNIPPET_CHARS = 360

    def __init__(self, settings: Settings):
        """Store provider configuration and secret keys."""
        self.settings = settings

    def search(self, query: str, max_results: int = 5) -> WebSearchResponse:
        """Run a web search with the configured provider."""
        provider = self.settings.web_search_provider.lower().strip()
        if provider == "auto":
            provider = self._choose_available_provider()
        if provider == "tavily":
            return self._search_tavily(query, max_results)
        if provider in {"you", "you.com", "youcom"}:
            return self._search_you(query, max_results)
        raise ValueError(
            "Aucun provider web valide n'est configuré. Utilise 'tavily', 'you' ou 'auto'."
        )

    def _choose_available_provider(self) -> str:
        """Select the first provider with an available API key."""
        if self.settings.you_api_key:
            return "you"
        if self.settings.tavily_api_key:
            return "tavily"
        raise ValueError("Aucune clé API Tavily ou You.com n'est configurée.")

    def _search_tavily(self, query: str, max_results: int) -> WebSearchResponse:
        """Search with Tavily's `/search` endpoint."""
        if not self.settings.tavily_api_key:
            raise ValueError("TAVILY_API_KEY est absent.")
        response = requests.post(
            "https://api.tavily.com/search",
            headers={
                "Authorization": f"Bearer {self.settings.tavily_api_key.get_secret_value()}",
                "Content-Type": "application/json",
            },
            json={
                "query": query,
                "search_depth": "basic",
                "include_answer": True,
                "include_raw_content": False,
                "max_results": max_results,
            },
            timeout=self.settings.llm_timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()
        results = [
            self._normalize_tavily_result(item)
            for item in payload.get("results", [])
            if isinstance(item, dict)
        ]
        return WebSearchResponse(
            provider="tavily",
            query=str(payload.get("query") or query),
            answer=str(payload.get("answer") or self._summarize_results(results)),
            results=results,
        )

    def _search_you(self, query: str, max_results: int) -> WebSearchResponse:
        """Search with You.com's `/v1/search` endpoint."""
        if not self.settings.you_api_key:
            raise ValueError("YOU_API_KEY est absent.")
        response = requests.post(
            "https://api.you.com/v1/search",
            headers={
                "X-API-Key": self.settings.you_api_key.get_secret_value(),
                "Content-Type": "application/json",
            },
            json={"query": query, "count": max_results},
            timeout=self.settings.llm_timeout_seconds,
        )
        response.raise_for_status()
        payload = response.json()
        results = self._normalize_you_payload(payload, max_results)
        return WebSearchResponse(
            provider="you",
            query=query,
            answer=self._summarize_results(results),
            results=results,
        )

    @staticmethod
    def _normalize_tavily_result(item: dict[str, Any]) -> WebSearchResult:
        """Convert one Tavily result into the shared response shape."""
        return WebSearchResult(
            title=str(item.get("title") or "Source web"),
            url=str(item.get("url") or ""),
            snippet=WebSearchService._clean_snippet(str(item.get("content") or "")),
            score=float(item["score"]) if isinstance(item.get("score"), int | float) else None,
        )

    def _normalize_you_payload(
        self, payload: dict[str, Any], max_results: int
    ) -> list[WebSearchResult]:
        """Convert You.com web/news sections into the shared response shape."""
        raw_results = self._extract_you_results(payload)
        normalized: list[WebSearchResult] = []
        for item in raw_results[:max_results]:
            if not isinstance(item, dict):
                continue
            snippet = str(
                item.get("snippet")
                or item.get("description")
                or item.get("content")
                or self._join_highlights(item)
            )
            normalized.append(
                WebSearchResult(
                    title=str(item.get("title") or item.get("name") or "Source web"),
                    url=str(item.get("url") or item.get("link") or ""),
                    snippet=self._clean_snippet(snippet),
                    score=(
                        float(item["score"])
                        if isinstance(item.get("score"), int | float)
                        else None
                    ),
                )
            )
        return normalized

    @staticmethod
    def _extract_you_results(payload: dict[str, Any]) -> list[dict[str, Any]]:
        """Extract search results from the known You.com response variants."""
        results = payload.get("results")
        if isinstance(results, list):
            return results
        # Current API nests sections under "results" ({"results": {"web": [...], "news": [...]}});
        # older responses put them at the top level.
        container = results if isinstance(results, dict) else payload
        hits: list[dict[str, Any]] = []
        for section_name in ("web", "news"):
            section = container.get(section_name)
            if isinstance(section, list):
                hits.extend(section)
            elif isinstance(section, dict) and isinstance(section.get("results"), list):
                hits.extend(section["results"])
        return hits

    @staticmethod
    def _join_highlights(item: dict[str, Any]) -> str:
        """Join You.com highlights when a direct snippet is not present."""
        highlights = item.get("highlights")
        if not isinstance(highlights, list):
            return ""
        return " ".join(str(highlight) for highlight in highlights[:3])

    @staticmethod
    def _summarize_results(results: list[WebSearchResult]) -> str:
        """Build a concise fallback answer from the highest ranked search snippets."""
        snippets = [result.snippet for result in results if result.snippet]
        if not snippets:
            return "Aucun résultat web exploitable n'a été retourné."
        return " ".join(snippets[:2])

    @classmethod
    def _clean_snippet(cls, text: str) -> str:
        """Remove markdown noise and keep source excerpts compact for the chat UI."""
        compact = " ".join(text.replace("#", " ").split())
        if len(compact) <= cls.MAX_SNIPPET_CHARS:
            return compact
        return f"{compact[: cls.MAX_SNIPPET_CHARS].rstrip()}..."
