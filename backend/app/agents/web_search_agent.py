"""Web-search specialist agent for the EnergyOps-AI graph."""

from typing import Any

from backend.app.services.web_search_service import WebSearchService


class WebSearchAgent:
    """Retrieve recent or external information from the public web."""

    def __init__(self, search_service: WebSearchService):
        """Create the agent with a configured search service."""
        self.search_service = search_service

    def run(self, query: str) -> dict[str, Any]:
        """Search the web and return a frontend-friendly result payload."""
        response = self.search_service.search(query)
        return {
            "provider": response.provider,
            "query": response.query,
            "summary": response.answer,
            "results": [
                {
                    "title": result.title,
                    "url": result.url,
                    "snippet": result.snippet,
                    "score": result.score,
                }
                for result in response.results
            ],
        }
