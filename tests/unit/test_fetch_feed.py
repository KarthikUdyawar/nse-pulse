"""NewsService.fetch_feed with a mocked RSS client (Sprint 2, S2-2). No network, temp SQLite."""

from pathlib import Path
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registers tables)
from app.core.database import Base
from app.models import FetchLog, NewsArticle, RSSFeed
from app.services.news_service import NewsService

FIXTURE = Path(__file__).parent.parent / "fixtures" / "sample_rss.xml"


@pytest.fixture
def session() -> Session:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    s = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)()
    yield s
    s.close()


@pytest.fixture
def feed(session: Session) -> RSSFeed:
    f = RSSFeed(name="test feed", url="https://feed.test/a.xml")
    session.add(f)
    session.commit()
    return f


def rss(items: list[tuple[str | None, str | None, str]]) -> str:
    body = "".join(
        f"<item><title>{t or ''}</title><link>{link or ''}</link>"
        f"<guid>{g}</guid><pubDate>Mon, 14 Dec 2026 10:00:00 GMT</pubDate></item>"
        for t, link, g in items
    )
    head = '<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>'
    return f"{head}{body}</channel></rss>"


def run(session: Session, feed: RSSFeed, *, status: int, content: str = "") -> FetchLog:
    svc = NewsService(session)
    with patch.object(svc.client, "fetch", return_value=(status, content, '"v2"', None)):
        return svc.fetch_feed(feed)


def test_200_stores_articles_and_logs_success(session: Session, feed: RSSFeed) -> None:
    content = FIXTURE.read_text(encoding="utf-8")
    log = run(session, feed, status=200, content=content)
    assert log.status == "success"
    assert log.articles_inserted > 0
    assert session.query(NewsArticle).count() == log.articles_inserted
    assert feed.last_status == "success"
    assert feed.etag == '"v2"'


def test_304_logs_not_modified_and_stores_no_articles(session: Session, feed: RSSFeed) -> None:
    log = run(session, feed, status=304)
    assert log.status == "not_modified"
    assert session.query(NewsArticle).count() == 0
    assert feed.last_status == "not_modified"
    assert feed.etag == '"v2"'


def test_client_error_logs_error_with_message(session: Session, feed: RSSFeed) -> None:
    svc = NewsService(session)
    with patch.object(svc.client, "fetch", side_effect=TimeoutError("boom")):
        log = svc.fetch_feed(feed)
    assert log.status == "error"
    assert log.error_message is not None and "boom" in log.error_message
    assert feed.last_status == "error"
    assert session.query(NewsArticle).count() == 0


def test_html_body_with_200_is_an_error_not_success(session: Session, feed: RSSFeed) -> None:
    log = run(session, feed, status=200, content="<html><body>Access denied</body></html>")
    assert log.status == "error"
    assert feed.last_status == "error"
    assert session.query(NewsArticle).count() == 0


def test_entries_without_title_or_link_are_skipped_not_inserted(
    session: Session, feed: RSSFeed
) -> None:
    content = rss(
        [
            ("Good item", "https://nse.test/good", "g1"),
            (None, "https://nse.test/no-title", "g2"),
            ("No link", None, "g3"),
        ]
    )
    log = run(session, feed, status=200, content=content)
    assert log.status == "success"
    assert log.articles_found == 3
    assert log.articles_inserted == 1
    assert session.query(NewsArticle).count() == 1
