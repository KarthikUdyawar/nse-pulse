from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.database import Base
from app.models import NewsArticle, RSSFeed
from app.services.news_service import NewsService


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        s.add(
            RSSFeed(
                name="t", url="https://example.com/f.xml", category="announcements", enabled=True
            )
        )
        s.commit()
        yield s


def add_article(session: Session, title: str, published_at: datetime, link: str) -> None:
    feed = session.query(RSSFeed).first()
    session.add(
        NewsArticle(
            feed_id=feed.id,
            title=title,
            link=link,
            published_at=published_at,
            processing_status="pending",
        )
    )
    session.commit()


def test_title_match_at_last_half_second_of_utc_day_is_duplicate(session: Session) -> None:
    stored = datetime(2026, 12, 5, 23, 59, 59, 500000, tzinfo=UTC)
    add_article(session, "Board Meeting Intimation", stored, "https://x/1")
    svc = NewsService(session)
    assert svc.is_duplicate(None, "https://x/2", "Board Meeting Intimation", stored)


def test_same_title_on_different_utc_day_is_not_duplicate(session: Session) -> None:
    stored = datetime(2026, 12, 5, 10, 0, 0, tzinfo=UTC)
    add_article(session, "Board Meeting Intimation", stored, "https://x/1")
    svc = NewsService(session)
    incoming = datetime(2026, 12, 6, 10, 0, 0, tzinfo=UTC)
    assert not svc.is_duplicate(None, "https://x/2", "Board Meeting Intimation", incoming)


def test_last_second_of_day_does_not_match_next_day_start(session: Session) -> None:
    stored = datetime(2026, 12, 5, 23, 59, 59, 500000, tzinfo=UTC)
    add_article(session, "Board Meeting Intimation", stored, "https://x/1")
    svc = NewsService(session)
    incoming = datetime(2026, 12, 6, 0, 0, 0, tzinfo=UTC)
    assert not svc.is_duplicate(None, "https://x/2", "Board Meeting Intimation", incoming)


def test_sub_second_stored_article_later_in_day_is_duplicate(session: Session) -> None:
    stored = datetime(2026, 12, 5, 23, 59, 59, 900000, tzinfo=UTC)
    add_article(session, "Board Meeting Intimation", stored, "https://x/1")
    svc = NewsService(session)
    incoming = datetime(2026, 12, 5, 23, 59, 59, 100000, tzinfo=UTC)
    assert svc.is_duplicate(None, "https://x/2", "Board Meeting Intimation", incoming)


def test_same_guid_is_duplicate_even_with_different_title_and_link(session: Session) -> None:
    feed = session.query(RSSFeed).first()
    session.add(
        NewsArticle(
            feed_id=feed.id,
            guid="guid-123",
            title="Original title",
            link="https://x/1",
            published_at=datetime(2026, 12, 5, 10, 0, 0, tzinfo=UTC),
            processing_status="pending",
        )
    )
    session.commit()
    svc = NewsService(session)
    assert svc.is_duplicate("guid-123", "https://x/other", "Different title", None)
