"""RSS/Atom feed parsing helpers."""
from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Optional

import feedparser


def parse_feed(content: str | bytes) -> feedparser.FeedParserDict:
    return feedparser.parse(content)


def normalize_timestamp(entry: dict[str, Any]) -> Optional[datetime]:
    """Extract and normalize published/updated timestamp to UTC."""
    for key in ("published_parsed", "updated_parsed"):
        parsed = entry.get(key)
        if parsed:
            try:
                return datetime(*parsed[:6], tzinfo=timezone.utc)
            except Exception:
                pass
    for key in ("published", "updated"):
        val = entry.get(key)
        if val:
            try:
                dt = parsedate_to_datetime(val)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt.astimezone(timezone.utc)
            except Exception:
                pass
    return None


def extract_entry(entry: dict[str, Any]) -> dict[str, Any]:
    """Normalize a single RSS entry."""
    guid = entry.get("id") or entry.get("guid") or entry.get("link")
    title = (entry.get("title") or "").strip()
    description = entry.get("summary") or entry.get("description") or ""
    link = entry.get("link") or ""
    published = normalize_timestamp(entry)
    return {
        "guid": str(guid) if guid else None,
        "title": title,
        "description": description.strip() if description else None,
        "link": link,
        "published_at": published,
    }
