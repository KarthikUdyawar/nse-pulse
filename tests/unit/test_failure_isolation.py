"""A failed DB write must not poison the session or stop other feeds (Sprint 2, S2-3)."""

import sqlite3
from collections.abc import Iterator
from typing import Any

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registers tables)
from app.core.database import Base
from app.models import FetchLog, NewsArticle, RSSFeed
from app.services.news_service import NewsService


def rss(guid_prefix: str) -> str:
    items = "".join(
        f"<item><title>{guid_prefix} story {i}</title>"
        f"<link>https://nse.test/{guid_prefix}/{i}</link>"
        f"<guid>{guid_prefix}-{i}</guid>"
        f"<pubDate>Mon, 14 Dec 2026 10:00:00 GMT</pubDate></item>"
        for i in range(2)
    )
    head = '<?xml version="1.0"?><rss version="2.0"><channel><title>x</title>'
    return f"{head}{items}</channel></rss>"


@pytest.fixture
def engine() -> Iterator[Engine]:
    eng = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    s = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)()
    yield s
    s.close()


@pytest.fixture
def fail_first_article_insert(engine: Engine) -> Iterator[dict[str, bool]]:
    """Simulate one real DB error (e.g. 'database is locked') on the first article INSERT."""
    state = {"armed": True}

    def boom(
        conn: Any, cursor: Any, statement: str, parameters: Any, context: Any, many: bool
    ) -> None:
        if state["armed"] and "INSERT INTO news_articles" in statement:
            state["armed"] = False
            raise sqlite3.OperationalError("database is locked")

    event.listen(engine, "before_cursor_execute", boom)
    yield state
    event.remove(engine, "before_cursor_execute", boom)


def make_feed(session: Session, name: str) -> RSSFeed:
    f = RSSFeed(name=name, url=f"https://feed.test/{name}.xml", enabled=True)
    session.add(f)
    session.commit()
    return f


def test_failed_article_write_leaves_session_usable(
    session: Session, fail_first_article_insert: dict[str, bool]
) -> None:
    feed = make_feed(session, "one")
    svc = NewsService(session)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(svc.client, "fetch", lambda url, **_kw: (200, rss("one"), None, None))
        log = svc.fetch_feed(feed)

    assert log.status == "error"
    assert session.query(NewsArticle).count() == 0
    assert session.query(FetchLog).filter_by(status="error").count() == 1
    assert session.get(RSSFeed, feed.id).last_status == "error"  # type: ignore[union-attr]


def test_one_failing_feed_does_not_stop_the_others(
    session: Session, fail_first_article_insert: dict[str, bool]
) -> None:
    feeds = [make_feed(session, n) for n in ("one", "two", "three")]
    svc = NewsService(session)

    def fake_fetch(url: str, **_kw: object) -> tuple[int, str, None, None]:
        name = url.split("/")[-1].removesuffix(".xml")
        return 200, rss(name), None, None

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(svc.client, "fetch", fake_fetch)
        logs = svc.fetch_all_enabled()

    assert len(logs) == 3
    status_by_feed = {log.feed_id: log.status for log in logs}
    assert status_by_feed == {feeds[0].id: "error", feeds[1].id: "success", feeds[2].id: "success"}
    for ok in feeds[1:]:
        assert session.query(NewsArticle).filter_by(feed_id=ok.id).count() == 2
    assert session.query(NewsArticle).filter_by(feed_id=feeds[0].id).count() == 0
