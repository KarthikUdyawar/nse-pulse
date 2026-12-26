"""Characterization tests for OllamaClient (Sprint 2 coverage slice 4).

HTTP goes through httpx.MockTransport. No live Ollama is contacted.
Tenacity retry sleeps are disabled so retries run instantly.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator

import httpx
import pytest
from tenacity import RetryError

from app.ai import ollama_client
from app.ai.ollama_client import OllamaClient

Handler = Callable[[httpx.Request], httpx.Response]

_VALID_INSIGHT = {
    "summary": "Q3 profit up",
    "category": "Financial Results",
    "sentiment": "positive",
    "confidence": 0.9,
    "key_points": ["profit up"],
    "market_relevance": "high",
}


@pytest.fixture
def mock_http(monkeypatch: pytest.MonkeyPatch) -> Iterator[Callable[[Handler], None]]:
    real_client = httpx.Client

    def install(handler: Handler) -> None:
        def make_client(**kwargs: object) -> httpx.Client:
            return real_client(transport=httpx.MockTransport(handler), **kwargs)

        monkeypatch.setattr(ollama_client.httpx, "Client", make_client)

    monkeypatch.setattr(OllamaClient.analyze_article.retry, "sleep", lambda seconds: None)
    yield install


def _generate_reply(text: str) -> Handler:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"response": text})

    return handler


def test_is_available_true_when_tags_return_200(mock_http: Callable[[Handler], None]) -> None:
    mock_http(lambda request: httpx.Response(200, json={"models": []}))

    assert OllamaClient().is_available() is True


def test_is_available_false_on_non_200(mock_http: Callable[[Handler], None]) -> None:
    mock_http(lambda request: httpx.Response(503))

    assert OllamaClient().is_available() is False


def test_is_available_false_when_unreachable(mock_http: Callable[[Handler], None]) -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    mock_http(refuse)

    assert OllamaClient().is_available() is False


def test_analyze_article_posts_json_request_and_parses_reply(
    mock_http: Callable[[Handler], None],
) -> None:
    sent: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        sent["url"] = str(request.url)
        sent["body"] = json.loads(request.content)
        return httpx.Response(200, json={"response": json.dumps(_VALID_INSIGHT)})

    mock_http(handler)

    result = OllamaClient().analyze_article("Results", "Quarterly results")

    assert sent["url"] == "http://localhost:11434/api/generate"
    body = sent["body"]
    assert isinstance(body, dict)
    assert body["stream"] is False
    assert body["format"] == "json"
    assert result.summary == "Q3 profit up"
    assert result.confidence == 0.9


def test_analyze_article_strips_markdown_fences(mock_http: Callable[[Handler], None]) -> None:
    fenced = "```json\n" + json.dumps(_VALID_INSIGHT) + "\n```"
    mock_http(_generate_reply(fenced))

    assert OllamaClient().analyze_article("Results", "").category == "Financial Results"


def test_analyze_article_retries_then_gives_up_on_bad_json(
    mock_http: Callable[[Handler], None],
) -> None:
    calls: list[bool] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(True)
        return httpx.Response(200, json={"response": "not json"})

    mock_http(handler)

    with pytest.raises(RetryError):
        OllamaClient().analyze_article("Results", "")

    assert len(calls) == 3


def test_generate_briefing_parses_fenced_reply(mock_http: Callable[[Handler], None]) -> None:
    payload = {"summary": "Quiet day", "key_developments": ["Dividend declared"]}
    mock_http(_generate_reply("```json\n" + json.dumps(payload) + "\n```"))

    result = OllamaClient().generate_briefing("- Dividend declared")

    assert result.summary == "Quiet day"
    assert result.key_developments == ["Dividend declared"]


def test_generate_briefing_raises_on_server_error(mock_http: Callable[[Handler], None]) -> None:
    mock_http(lambda request: httpx.Response(500))

    with pytest.raises(httpx.HTTPStatusError):
        OllamaClient().generate_briefing("- anything")
