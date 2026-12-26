"""News collection and persistence service."""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.collectors.normalizer import canonicalize_url, normalize_title
from app.collectors.parser import extract_entry, parse_feed
from app.collectors.rss_client import RSSClient
from app.models import FetchLog, NewsArticle, RSSFeed

logger = logging.getLogger(__name__)


class NewsService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.client = RSSClient()

    def is_duplicate(
        self, guid: str | None, link: str, title: str, published_at: datetime | None
    ) -> bool:
        if guid and self.session.query(NewsArticle).filter_by(guid=guid).first():
            return True
        canonical = canonicalize_url(link)
        if self.session.query(NewsArticle).filter_by(link=canonical).first():
            return True
        # Fallback: normalized title + published day
        if published_at and title:
            day_start = published_at.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            candidates = (
                self.session.query(NewsArticle)
                .filter(NewsArticle.published_at >= day_start, NewsArticle.published_at < day_end)
                .all()
            )
            norm = normalize_title(title)
            for c in candidates:
                if normalize_title(c.title) == norm:
                    return True
        return False

    def fetch_feed(self, feed: RSSFeed) -> FetchLog:
        started = datetime.now(UTC)
        log = FetchLog(
            feed_id=feed.id,
            started_at=started,
            status="running",
            articles_found=0,
            articles_inserted=0,
            duplicates=0,
        )
        self.session.add(log)
        self.session.flush()

        try:
            status, content, new_etag, new_lm = self.client.fetch(
                feed.url, etag=feed.etag, last_modified=feed.last_modified
            )
            if status == 304:
                log.status = "not_modified"
                log.completed_at = datetime.now(UTC)
                feed.last_fetched_at = log.completed_at
                feed.last_status = "not_modified"
                if new_etag:
                    feed.etag = new_etag
                if new_lm:
                    feed.last_modified = new_lm
                self.session.commit()
                return log

            parsed = parse_feed(content)
            entries = parsed.entries or []
            if not entries and (parsed.bozo or not parsed.get("version")):
                raise ValueError(f"not a readable feed: {parsed.get('bozo_exception')}")
            log.articles_found = len(entries)
            inserted = 0
            duplicates = 0

            for entry in entries:
                data = extract_entry(entry)
                if not data.title or not data.link:
                    continue
                if self.is_duplicate(data.guid, data.link, data.title, data.published_at):
                    duplicates += 1
                    continue
                article = NewsArticle(
                    feed_id=feed.id,
                    guid=data.guid,
                    title=data.title,
                    description=data.description,
                    link=canonicalize_url(data.link),
                    published_at=data.published_at,
                    first_seen_at=datetime.now(UTC),
                    processing_status="pending",
                )
                # Flush inside a savepoint so later entries see this row, and a unique
                # violation from a racing writer only rolls back this one article.
                try:
                    with self.session.begin_nested():
                        self.session.add(article)
                        self.session.flush()
                except IntegrityError:
                    duplicates += 1
                    continue
                inserted += 1

            log.articles_inserted = inserted
            log.duplicates = duplicates
            log.status = "success"
            log.completed_at = datetime.now(UTC)
            feed.last_fetched_at = log.completed_at
            feed.last_status = "success"
            if new_etag:
                feed.etag = new_etag
            if new_lm:
                feed.last_modified = new_lm
            self.session.commit()
            logger.info(
                "Feed %s: found=%d inserted=%d duplicates=%d",
                feed.name,
                log.articles_found,
                inserted,
                duplicates,
            )
        except Exception as e:
            # A failed flush leaves the session unusable until rolled back. The log row
            # from this attempt is rolled back too, so re-add it and record the error.
            self.session.rollback()
            logger.exception("Failed to fetch feed %s", feed.name)
            self.session.add(log)
            log.status = "error"
            log.error_message = str(e)[:2000]
            log.completed_at = datetime.now(UTC)
            feed.last_status = "error"
            feed.last_fetched_at = log.completed_at
            self.session.commit()

        return log

    def fetch_all_enabled(self) -> list[FetchLog]:
        feeds = self.session.query(RSSFeed).filter_by(enabled=True).all()
        logs = []
        for feed in feeds:
            try:
                logs.append(self.fetch_feed(feed))
            except Exception:
                logger.exception("Unexpected error on feed %s", feed.id)
        return logs
