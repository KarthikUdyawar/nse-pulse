"""RSS client retry, status and size policy (Sprint 2, S2-1). No network: MockTransport only."""

from collections.abc import Callable

import httpx
import pytest

from app.collectors.rss_client import MAX_FEED_BYTES, FeedTooLargeError, RSSClient

URL = "https://feed.test/announcements.xml"
FEED = b'<?xml version="1.0"?><rss version="2.0"><channel></channel></rss>'
LAST_MODIFIED = "Mon, 14 Dec 2026 10:00:00 GMT"


def scripted(
    *responses: httpx.Response | Exception,
) -> tuple[Callable[[httpx.Request], httpx.Response], list[httpx.Request]]:
    """Each call returns the next response, or raises the next exception."""
    calls: list[httpx.Request] = []
    queue = list(responses)

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    return handler, calls


def make_client(
    handler: Callable[[httpx.Request], httpx.Response], max_retries: int | None = None
) -> RSSClient:
    client = RSSClient(transport=httpx.MockTransport(handler), sleep=lambda _s: None)
    if max_retries is not None:
        client.settings = client.settings.model_copy(update={"rss_max_retries": max_retries})
    return client


@pytest.mark.parametrize("code", [500, 503])
def test_5xx_is_retried_up_to_configured_attempts(code: int) -> None:
    handler, calls = scripted(
        httpx.Response(code), httpx.Response(code), httpx.Response(200, content=FEED)
    )
    with pytest.raises(httpx.HTTPStatusError):
        make_client(handler, max_retries=2).fetch(URL)
    assert len(calls) == 2


def test_429_then_200_succeeds() -> None:
    handler, calls = scripted(httpx.Response(429), httpx.Response(200, content=FEED))
    status, body, _, _ = make_client(handler).fetch(URL)
    assert status == 200
    assert body == FEED.decode()
    assert len(calls) == 2


def test_other_4xx_is_not_retried() -> None:
    handler, calls = scripted(httpx.Response(404))
    with pytest.raises(httpx.HTTPStatusError):
        make_client(handler).fetch(URL)
    assert len(calls) == 1


def test_timeout_then_200_succeeds() -> None:
    handler, calls = scripted(httpx.ReadTimeout("slow"), httpx.Response(200, content=FEED))
    status, body, _, _ = make_client(handler).fetch(URL)
    assert status == 200
    assert body == FEED.decode()
    assert len(calls) == 2


def test_persistent_timeout_raises_after_configured_attempts() -> None:
    handler, calls = scripted(httpx.ReadTimeout("slow"), httpx.ReadTimeout("slow"))
    with pytest.raises(httpx.TimeoutException):
        make_client(handler, max_retries=2).fetch(URL)
    assert len(calls) == 2


def test_304_returns_no_body_and_keeps_validators() -> None:
    handler, calls = scripted(httpx.Response(304))
    status, body, etag, last_modified = make_client(handler).fetch(
        URL, etag='"abc"', last_modified=LAST_MODIFIED
    )
    assert status == 304
    assert body == ""
    assert etag == '"abc"'
    assert last_modified == LAST_MODIFIED
    assert calls[0].headers["If-None-Match"] == '"abc"'


def test_oversize_body_is_an_error_not_truncated() -> None:
    handler, calls = scripted(httpx.Response(200, content=b"x" * (MAX_FEED_BYTES + 1)))
    with pytest.raises(FeedTooLargeError):
        make_client(handler).fetch(URL)
    assert len(calls) == 1


def test_body_at_size_limit_is_accepted() -> None:
    handler, _ = scripted(httpx.Response(200, content=b"x" * MAX_FEED_BYTES))
    _, body, _, _ = make_client(handler).fetch(URL)
    assert len(body) == MAX_FEED_BYTES
