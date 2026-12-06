"""RSS/Atom feed parsing helpers."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import feedparser


@dataclass(frozen=True)
class ArticleEntry:
    guid: str | None
    title: str
    description: str | None
    link: str
    published_at: datetime | None


def parse_feed(content: str | bytes) -> feedparser.FeedParserDict:
    return feedparser.parse(content)


def normalize_timestamp(entry: feedparser.FeedParserDict) -> datetime | None:
    """Extract and normalize published/updated timestamp to UTC."""
    for key in ("published_parsed", "updated_parsed"):
        parsed = entry.get(key)
        if parsed:
            try:
                return datetime(*parsed[:6]).replace(tzinfo=UTC)
            except Exception:
                pass
    for key in ("published", "updated"):
        val = entry.get(key)
        if val:
            try:
                dt = parsedate_to_datetime(val)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=UTC)
                return dt.astimezone(UTC)
            except Exception:
                pass
    return None


def extract_entry(entry: feedparser.FeedParserDict) -> ArticleEntry:
    """Normalize a single RSS entry."""
    guid = entry.get("id") or entry.get("guid") or entry.get("link")
    title = (entry.get("title") or "").strip()
    description = entry.get("summary") or entry.get("description") or ""
    link = entry.get("link") or ""
    published = normalize_timestamp(entry)
    return ArticleEntry(
        guid=str(guid) if guid else None,
        title=title,
        description=description.strip() if description else None,
        link=link,
        published_at=published,
    )
