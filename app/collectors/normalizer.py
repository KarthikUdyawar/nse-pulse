"""Article normalization utilities."""

from __future__ import annotations

import re
from urllib.parse import urlparse, urlunparse


def canonicalize_url(url: str) -> str:
    """Simple URL canonicalization for duplicate detection."""
    try:
        parsed = urlparse(url.strip())
        # Drop fragment and trailing slash
        path = parsed.path.rstrip("/") or "/"
        return urlunparse(
            (parsed.scheme.lower(), parsed.netloc.lower(), path, "", parsed.query, "")
        )
    except Exception:
        return url.strip()


def normalize_title(title: str) -> str:
    """Normalize title for fallback duplicate detection."""
    t = title.lower().strip()
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"[^\w\s]", "", t)
    return t
