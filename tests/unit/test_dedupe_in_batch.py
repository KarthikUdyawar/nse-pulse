"""Duplicates inside one feed, and a unique-constraint race (Sprint 2, S2-4). Temp SQLite."""

from collections.abc import Iterator
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registers tables)
from app.core.database import Base
from app.models import FetchLog, NewsArticle, RSSFeed
from app.services.news_service import NewsService

PUB = "<pubDate>Mon, 14 Dec 2026 10:00:00 GMT</pubDate>"


def feed_xml(items: list[str]) -> str:
    head = '<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>'
    return f"{head}{''.join(items)}</channel></rss>"


def item(title: str, link: str, guid: str | None) -> str:
    guid_xml = f"<guid>{guid}</guid>" if guid is not None else ""
    return f"<item><title>{title}</title><link>{link}</link>{guid_xml}{PUB}</item>"


@pytest.fixture
def session() -> Iterator[Session]:
    engine: Engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    s = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)()
    yield s
    s.close()
    engine.dispose()


@pytest.fixture
def feed(session: Session) -> RSSFeed:
    f = RSSFeed(name="batch", url="https://feed.test/batch.xml")
    session.add(f)
    session.commit()
    return f


def fetch(session: Session, feed: RSSFeed, body: str) -> FetchLog:
    svc = NewsService(session)
    with patch.object(svc.client, "fetch", return_value=(200, body, None, None)):
        return svc.fetch_feed(feed)


def test_same_guid_twice_in_one_feed_stores_one(session: Session, feed: RSSFeed) -> None:
    body = feed_xml(
        [
            item("First story", "https://nse.test/a", "g1"),
            item("Other headline", "https://nse.test/b", "g1"),
        ]
    )
    log = fetch(session, feed, body)
    assert log.status == "success"
    assert log.articles_inserted == 1
    assert log.duplicates == 1
    assert session.query(NewsArticle).count() == 1


def test_same_link_without_guid_twice_in_one_feed_stores_one(
    session: Session, feed: RSSFeed
) -> None:
    body = feed_xml(
        [
            item("Story A", "https://nse.test/same", None),
            item("Story B", "https://nse.test/same", None),
        ]
    )
    log = fetch(session, feed, body)
    assert log.status == "success"
    assert log.articles_inserted == 1
    assert session.query(NewsArticle).count() == 1


def test_same_title_same_day_twice_in_one_feed_stores_one(session: Session, feed: RSSFeed) -> None:
    body = feed_xml(
        [
            item("Board meeting notice", "https://nse.test/x", "g1"),
            item("  board   MEETING notice ", "https://nse.test/y", "g2"),
        ]
    )
    log = fetch(session, feed, body)
    assert log.status == "success"
    assert log.articles_inserted == 1
    assert log.duplicates == 1
    assert session.query(NewsArticle).count() == 1


def test_unique_violation_from_a_racing_writer_counts_as_duplicate(
    session: Session, feed: RSSFeed
) -> None:
    # Simulate another process inserting between our check and our insert:
    # the application check says "not a duplicate", the database unique constraint says no.
    body = feed_xml(
        [
            item("First", "https://nse.test/a", "g1"),
            item("Second", "https://nse.test/b", "g1"),
        ]
    )
    svc = NewsService(session)
    with (
        patch.object(svc.client, "fetch", return_value=(200, body, None, None)),
        patch.object(svc, "is_duplicate", return_value=False),
    ):
        log = svc.fetch_feed(feed)
    assert log.status == "success"
    assert log.articles_inserted == 1
    assert log.duplicates == 1
    assert session.query(NewsArticle).count() == 1
    assert session.query(FetchLog).filter_by(status="success").count() == 1
