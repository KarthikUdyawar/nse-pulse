"""Characterization tests for InsightService (Sprint 2 coverage slice 2).

Ollama is stubbed: tests never call a live model.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registers tables)
from app.ai.ollama_client import OllamaClient
from app.core.database import Base
from app.models import ArticleEntity, ArticleInsight, Company, NewsArticle, RSSFeed
from app.services.company_service import CompanyService
from app.services.insight_service import InsightService


@pytest.fixture
def session() -> Iterator[Session]:
    eng = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(eng)
    factory = sessionmaker(bind=eng, autoflush=False, expire_on_commit=False)
    s = factory()
    yield s
    s.close()
    eng.dispose()


@pytest.fixture(autouse=True)
def ollama_down(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(OllamaClient, "is_available", lambda self: False)


def _feed(s: Session) -> RSSFeed:
    feed = RSSFeed(
        name="NSE", url="https://nse.test/feed.xml", category="announcements", enabled=True
    )
    s.add(feed)
    s.commit()
    return feed


def _company(s: Session, name: str, symbol: str, sector: str) -> Company:
    company = Company(name=name, symbol=symbol, sector=sector, aliases=[])
    s.add(company)
    s.commit()
    return company


def _article(
    s: Session, feed: RSSFeed, title: str, first_seen: datetime, status: str = "pending"
) -> NewsArticle:
    slug = title.replace(" ", "-")
    article = NewsArticle(
        feed_id=feed.id,
        guid=f"guid-{slug}",
        title=title,
        description=f"{title} details",
        link=f"https://nse.test/{slug}",
        published_at=first_seen,
        first_seen_at=first_seen,
        processing_status=status,
    )
    s.add(article)
    s.commit()
    return article


def _insight(s: Session, article: NewsArticle, sentiment: str) -> None:
    s.add(
        ArticleInsight(
            article_id=article.id,
            category="General Announcements",
            sentiment=sentiment,
            confidence=0.5,
            summary=article.title,
            key_points=[],
            market_relevance="",
            model_name=None,
            processed_at=datetime.now(UTC),
        )
    )
    s.commit()


def _link(s: Session, article: NewsArticle, company: Company) -> None:
    s.add(ArticleEntity(article_id=article.id, company_id=company.id, confidence=1.0))
    s.commit()


def test_claim_pending_marks_only_the_batch_as_processing(session: Session) -> None:
    feed = _feed(session)
    now = datetime.now(UTC)
    for i in range(3):
        _article(session, feed, f"story {i}", now - timedelta(minutes=i))

    claimed = InsightService(session).claim_pending(batch_size=2)

    assert len(claimed) == 2
    assert all(a.processing_status == "processing" for a in claimed)
    assert session.query(NewsArticle).filter_by(processing_status="pending").count() == 1


def test_process_pending_batch_stores_rule_based_insight_without_ollama(
    session: Session,
) -> None:
    feed = _feed(session)
    _company(session, "Reliance Industries", "RELIANCE", "Energy")
    article = _article(session, feed, "Reliance Industries declares dividend", datetime.now(UTC))

    done = InsightService(session).process_pending_batch(batch_size=5)

    insight = session.query(ArticleInsight).filter_by(article_id=article.id).one()
    assert done == 1
    assert article.processing_status == "completed"
    assert insight.model_name is None
    assert insight.summary == article.title
    assert session.query(ArticleEntity).filter_by(article_id=article.id).count() == 1


def test_process_article_marks_failed_when_processing_raises(
    session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    def boom(self: CompanyService, article: NewsArticle) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(CompanyService, "link_entities", boom)
    feed = _feed(session)
    article = _article(session, feed, "Any story", datetime.now(UTC))

    ok = InsightService(session).process_article(article)

    assert ok is False
    assert article.processing_status == "failed"


def test_process_article_keeps_rule_result_when_ollama_analysis_fails(
    session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(self: OllamaClient, title: str, description: str) -> None:
        raise RuntimeError("model down")

    monkeypatch.setattr(OllamaClient, "is_available", lambda self: True)
    monkeypatch.setattr(OllamaClient, "analyze_article", fail)
    feed = _feed(session)
    article = _article(session, feed, "Board meeting on Monday", datetime.now(UTC))

    ok = InsightService(session).process_article(article)

    insight = session.query(ArticleInsight).filter_by(article_id=article.id).one()
    assert ok is True
    assert article.processing_status == "completed"
    assert insight.model_name is None


def test_get_overview_counts_today_week_and_sentiment(session: Session) -> None:
    feed = _feed(session)
    now = datetime.now(UTC)
    today = _article(session, feed, "Today story", now)
    three_days = _article(session, feed, "Three day story", now - timedelta(days=3))
    ten_days = _article(session, feed, "Ten day story", now - timedelta(days=10))
    _insight(session, today, "positive")
    _insight(session, three_days, "negative")
    _insight(session, ten_days, "positive")

    overview = InsightService(session).get_overview()

    assert overview.total_today == 1
    assert overview.total_week == 2
    assert overview.positive == 2
    assert overview.negative == 1
    assert overview.neutral == 0
    assert overview.latest_briefing is None


def test_trending_companies_counts_by_window_and_drops_inactive(session: Session) -> None:
    feed = _feed(session)
    infosys = _company(session, "Infosys", "INFY", "IT")
    stale = _company(session, "Old Co", "OLDCO", "IT")
    now = datetime.now(UTC)
    today = _article(session, feed, "Infosys today", now)
    three_days = _article(session, feed, "Infosys three days", now - timedelta(days=3))
    twenty_days = _article(session, feed, "Infosys twenty days", now - timedelta(days=20))
    old = _article(session, feed, "Old Co sixty days", now - timedelta(days=60))
    for article in (today, three_days, twenty_days):
        _link(session, article, infosys)
    _link(session, old, stale)
    _insight(session, today, "positive")

    result = InsightService(session).trending_companies()

    assert [t.symbol for t in result] == ["INFY"]
    assert result[0].count_today == 1
    assert result[0].count_7d == 2
    assert result[0].count_30d == 3
    assert result[0].sentiment_dist.positive == 1


def test_sector_insights_totals_sentiment_and_top_companies(session: Session) -> None:
    feed = _feed(session)
    infosys = _company(session, "Infosys", "INFY", "IT")
    tcs = _company(session, "TCS", "TCS", "IT")
    reliance = _company(session, "Reliance", "RELIANCE", "Energy")
    now = datetime.now(UTC)
    a1 = _article(session, feed, "Infosys news", now)
    a2 = _article(session, feed, "TCS news", now)
    a3 = _article(session, feed, "Reliance news", now)
    _link(session, a1, infosys)
    _link(session, a2, tcs)
    _link(session, a3, reliance)
    _insight(session, a1, "positive")
    _insight(session, a2, "negative")

    by_sector = {s.sector: s for s in InsightService(session).sector_insights()}

    it = by_sector["IT"]
    assert it.announcement_count == 2
    assert it.sentiment_dist.positive == 1
    assert it.sentiment_dist.negative == 1
    assert {c.symbol for c in it.top_companies} == {"INFY", "TCS"}
    assert by_sector["Energy"].announcement_count == 1


def test_daily_briefing_is_none_without_articles(session: Session) -> None:
    assert InsightService(session).generate_daily_briefing(date(2026, 12, 1)) is None


def test_daily_briefing_rule_based_fallback_is_reused(session: Session) -> None:
    feed = _feed(session)
    now = datetime.now(UTC)
    _article(session, feed, "Story one", now)
    svc = InsightService(session)

    first = svc.generate_daily_briefing(now.date())
    second = svc.generate_daily_briefing(now.date())

    assert first is not None
    assert first.model_name == "rule-based"
    assert "Story one" in first.summary
    assert second is not None
    assert second.id == first.id
