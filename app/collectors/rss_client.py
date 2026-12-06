"""HTTP client for fetching RSS feeds with ETag / Last-Modified support."""
from __future__ import annotations

import logging
from typing import Optional

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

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


class RSSClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        # NSE feeds can be large / slow behind Akamai — use a generous timeout
        self.timeout = httpx.Timeout(
            connect=15.0,
            read=float(self.settings.rss_request_timeout),
            write=15.0,
            pool=15.0,
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=2, min=2, max=20),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
        reraise=True,
    )
    def fetch(
        self,
        url: str,
        etag: Optional[str] = None,
        last_modified: Optional[str] = None,
    ) -> tuple[int, str, Optional[str], Optional[str]]:
        """
        Returns (status_code, content, new_etag, new_last_modified).
        304 means not modified.
        """
        headers = dict(DEFAULT_HEADERS)
        if etag:
            headers["If-None-Match"] = etag
        if last_modified:
            headers["If-Modified-Since"] = last_modified

        with httpx.Client(timeout=self.timeout, follow_redirects=True) as client:
            resp = client.get(url, headers=headers)
            new_etag = resp.headers.get("ETag")
            new_lm = resp.headers.get("Last-Modified")
            if resp.status_code == 304:
                return 304, "", new_etag or etag, new_lm or last_modified
            resp.raise_for_status()
            # Bound response size (10 MB — announcement feeds can be large)
            content = resp.text
            if len(content) > 10_000_000:
                content = content[:10_000_000]
            return resp.status_code, content, new_etag, new_lm
