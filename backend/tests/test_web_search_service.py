"""Tests for the EnergyOps-AI web-search provider adapter."""

from types import SimpleNamespace

from pydantic import SecretStr

from backend.app.core.settings import Settings
from backend.app.services.web_search_service import WebSearchService


class FakeResponse:
    """Small response stub matching the requests API used by WebSearchService."""

    def __init__(self, payload: dict):
        """Store the fake JSON payload."""
        self.payload = payload

    def raise_for_status(self) -> None:
        """Pretend the provider returned a successful response."""

    def json(self) -> dict:
        """Return the fake provider payload."""
        return self.payload


def test_tavily_search_payload_and_normalization(monkeypatch):
    """Tavily responses should be normalized without leaking provider details."""
    calls = []

    def fake_post(url, headers, json, timeout):  # noqa: ANN001
        calls.append(SimpleNamespace(url=url, headers=headers, json=json, timeout=timeout))
        return FakeResponse(
            {
                "query": "actualite energie",
                "answer": "Résumé Tavily.",
                "results": [
                    {
                        "title": "Source A",
                        "url": "https://example.com/a",
                        "content": "Contenu A",
                        "score": 0.91,
                    }
                ],
            }
        )

    settings = Settings(
        web_search_provider="tavily",
        tavily_api_key=SecretStr("test-tavily-key"),
    )
    monkeypatch.setattr("backend.app.services.web_search_service.requests.post", fake_post)

    response = WebSearchService(settings).search("actualite energie", max_results=3)

    assert calls[0].url == "https://api.tavily.com/search"
    assert calls[0].headers["Authorization"].startswith("Bearer ")
    assert calls[0].json["include_answer"] is True
    assert calls[0].json["max_results"] == 3
    assert response.provider == "tavily"
    assert response.answer == "Résumé Tavily."
    assert response.results[0].title == "Source A"


def test_you_search_payload_and_normalization(monkeypatch):
    """You.com responses should support the web section response shape."""
    calls = []

    def fake_post(url, headers, json, timeout):  # noqa: ANN001
        calls.append(SimpleNamespace(url=url, headers=headers, json=json, timeout=timeout))
        return FakeResponse(
            {
                "web": {
                    "results": [
                        {
                            "title": "Source B",
                            "url": "https://example.com/b",
                            "snippet": "Contenu B",
                        }
                    ]
                }
            }
        )

    settings = Settings(
        web_search_provider="you",
        you_api_key=SecretStr("test-you-key"),
    )
    monkeypatch.setattr("backend.app.services.web_search_service.requests.post", fake_post)

    response = WebSearchService(settings).search("actualite stations", max_results=2)

    assert calls[0].url == "https://api.you.com/v1/search"
    assert calls[0].headers["X-API-Key"] == "test-you-key"
    assert calls[0].json == {"query": "actualite stations", "count": 2}
    assert response.provider == "you"
    assert response.results[0].snippet == "Contenu B"


def test_auto_provider_prefers_you_when_available(monkeypatch):
    """Auto mode should select You.com first when both keys exist."""
    monkeypatch.setattr(
        "backend.app.services.web_search_service.WebSearchService._search_you",
        lambda self, query, max_results: "you-called",
    )
    settings = Settings(
        web_search_provider="auto",
        tavily_api_key=SecretStr("test-tavily-key"),
        you_api_key=SecretStr("test-you-key"),
    )

    assert WebSearchService(settings).search("test") == "you-called"


def test_you_search_reads_results_nested_by_section(monkeypatch):
    """Current You.com shape: {"results": {"web": [...], "news": [...]}} (it returned 0 hits)."""
    payload = {
        "results": {
            "web": [
                {
                    "title": "Prix des carburants",
                    "url": "https://www.prix-carburants.gouv.fr/actualites/",
                    "description": "Site du ministère.",
                    "snippets": ["Evolution des marges."],
                }
            ],
            "news": [{"title": "Paiement", "url": "https://example.com/n", "description": "N"}],
        },
        "metadata": {"query": "q"},
    }
    monkeypatch.setattr(
        "backend.app.services.web_search_service.requests.post",
        lambda *a, **k: FakeResponse(payload),
    )
    settings = Settings(web_search_provider="you", you_api_key=SecretStr("k"))

    response = WebSearchService(settings).search("actualités paiement carburant", max_results=5)

    assert [r.title for r in response.results] == ["Prix des carburants", "Paiement"]
    assert response.results[0].snippet == "Site du ministère."
    assert response.answer != "Aucun résultat web exploitable n'a été retourné."
