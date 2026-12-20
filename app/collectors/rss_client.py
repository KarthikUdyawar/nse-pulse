"""HTTP client for fetching RSS feeds with ETag / Last-Modified support."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)

# NSE (and many CDNs) reject non-browser User-Agents or time out on them.
DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate",
    "Connection": "keep-alive",
}

MAX_FEED_BYTES = 10_000_000
BACKOFF_BASE_SECONDS = 2.0
BACKOFF_MAX_SECONDS = 20.0


class FeedTooLargeError(Exception):
    """Feed body exceeded MAX_FEED_BYTES. Never truncated, so it is never treated as complete."""


def _is_retryable_status(code: int) -> bool:
    return code == 429 or code >= 500


class RSSClient:
    def __init__(
        self,
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.settings = get_settings()
        # NSE feeds can be large / slow behind Akamai — use a generous timeout
        self.timeout = httpx.Timeout(
            connect=15.0,
            read=float(self.settings.rss_request_timeout),
            write=15.0,
            pool=15.0,
        )
        self._transport = transport
        self._sleep = sleep

    def fetch(
        self,
        url: str,
        etag: str | None = None,
        last_modified: str | None = None,
    ) -> tuple[int, str, str | None, str | None]:
        """
        Returns (status_code, content, new_etag, new_last_modified).
        304 means not modified.

        Total attempts = rss_max_retries. Timeouts, network errors, 429 and 5xx are retried
        with exponential backoff. Other 4xx fail at once. Oversize bodies raise FeedTooLargeError.
        """
        headers = dict(DEFAULT_HEADERS)
        if etag:
            headers["If-None-Match"] = etag
        if last_modified:
            headers["If-Modified-Since"] = last_modified

        attempts = max(1, self.settings.rss_max_retries)
        last_error: httpx.HTTPError | None = None
        for attempt in range(1, attempts + 1):
            try:
                return self._get_once(url, headers, etag, last_modified)
            except httpx.HTTPStatusError as exc:
                if not _is_retryable_status(exc.response.status_code):
                    raise
                last_error = exc
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                last_error = exc

            if attempt < attempts:
                delay = min(BACKOFF_MAX_SECONDS, BACKOFF_BASE_SECONDS * 2 ** (attempt - 1))
                logger.warning(
                    "RSS fetch failed (attempt %d/%d) url=%s error=%s; retrying in %.0fs",
                    attempt,
                    attempts,
                    url,
                    last_error,
                    delay,
                )
                self._sleep(delay)

        assert last_error is not None
        raise last_error

    def _get_once(
        self,
        url: str,
        headers: dict[str, str],
        etag: str | None,
        last_modified: str | None,
    ) -> tuple[int, str, str | None, str | None]:
        with (
            httpx.Client(
                timeout=self.timeout,
                follow_redirects=True,
                transport=self._transport,
            ) as client,
            client.stream("GET", url, headers=headers) as resp,
        ):
            new_etag = resp.headers.get("ETag")
            new_lm = resp.headers.get("Last-Modified")
            if resp.status_code == 304:
                return 304, "", new_etag or etag, new_lm or last_modified
            resp.raise_for_status()

            chunks: list[bytes] = []
            size = 0
            for chunk in resp.iter_bytes():
                size += len(chunk)
                if size > MAX_FEED_BYTES:
                    raise FeedTooLargeError(f"feed exceeds {MAX_FEED_BYTES} bytes: {url}")
                chunks.append(chunk)
            body = b"".join(chunks).decode(resp.encoding or "utf-8", errors="replace")
            return resp.status_code, body, new_etag, new_lm
