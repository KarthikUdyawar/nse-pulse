"""Characterization tests for /feeds and /news routes (Sprint 2 coverage slice 5).

App is built with create_app() but the lifespan is not run (no init_db).
Sessions use in-memory SQLite. NewsService.fetch_feed is stubbed.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registers tables)
from app.core.database import Base, get_db
from app.main import create_app
from app.models import ArticleEntity, ArticleInsight, Company, NewsArticle, RSSFeed
from app.services.news_service import NewsService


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


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    app = create_app()
    app.dependency_overrides[get_db] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


def _seed_article(s: Session) -> NewsArticle:
    feed = RSSFeed(name="NSE", url="https://nse.test/feed.xml", category="ann", enabled=True)
    company = Company(name="Infosys Ltd", symbol="INFY", sector="IT", aliases=[])
    s.add_all([feed, company])
    s.flush()
    article = NewsArticle(
        feed_id=feed.id,
        title="Infosys Q3 results",
        link="https://nse.test/a1",
        published_at=datetime(2026, 12, 1, tzinfo=UTC),
        first_seen_at=datetime(2026, 12, 1, tzinfo=UTC),
        processing_status="done",
    )
    s.add(article)
    s.flush()
    s.add(
        ArticleInsight(
            article_id=article.id,
            category="Financial Results",
            sentiment="positive",
            confidence=0.9,
            summary="Profit up",
            key_points=["profit up"],
            market_relevance="high",
        )
    )
    s.add(ArticleEntity(article_id=article.id, company_id=company.id, confidence=0.8))
    s.commit()
    return article


def test_create_feed_returns_201_and_lists_it(client: TestClient) -> None:
    payload = {"name": "BSE", "url": "https://bse.test/feed.xml", "category": "ann"}

    created = client.post("/feeds", json=payload)
    listed = client.get("/feeds")

    assert created.status_code == 201
    assert created.json()["url"] == "https://bse.test/feed.xml"
    assert [f["name"] for f in listed.json()] == ["BSE"]


def test_create_feed_rejects_duplicate_url(client: TestClient) -> None:
    payload = {"name": "BSE", "url": "https://bse.test/feed.xml", "category": "ann"}
    client.post("/feeds", json=payload)

    dup = client.post("/feeds", json=payload)

    assert dup.status_code == 400
    assert dup.json()["detail"] == "Feed URL already exists"


def test_update_feed_changes_only_sent_fields(client: TestClient, session: Session) -> None:
    feed = RSSFeed(name="NSE", url="https://nse.test/feed.xml", category="ann", enabled=True)
    session.add(feed)
    session.commit()

    resp = client.patch(f"/feeds/{feed.id}", json={"enabled": False})

    assert resp.status_code == 200
    assert resp.json()["enabled"] is False
    assert resp.json()["name"] == "NSE"


def test_update_missing_feed_returns_404(client: TestClient) -> None:
    resp = client.patch("/feeds/999", json={"enabled": False})

    assert resp.status_code == 404


def test_manual_fetch_returns_fetch_result(
    client: TestClient, session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    feed = RSSFeed(name="NSE", url="https://nse.test/feed.xml", category="ann", enabled=True)
    session.add(feed)
    session.commit()

    def fake_fetch(self: NewsService, f: RSSFeed) -> Any:
        return SimpleNamespace(
            status="success",
            articles_found=3,
            articles_inserted=2,
            duplicates=1,
            error_message=None,
        )

    monkeypatch.setattr(NewsService, "fetch_feed", fake_fetch)

    resp = client.post(f"/feeds/{feed.id}/fetch")

    assert resp.status_code == 200
    assert resp.json() == {
        "status": "success",
        "articles_found": 3,
        "articles_inserted": 2,
        "duplicates": 1,
        "error": None,
    }


def test_manual_fetch_missing_feed_returns_404(client: TestClient) -> None:
    assert client.post("/feeds/999/fetch").status_code == 404


def test_search_news_filters_by_query_symbol_and_category(
    client: TestClient, session: Session
) -> None:
    _seed_article(session)

    by_q = client.get("/news", params={"q": "infosys"})
    by_symbol = client.get("/news", params={"symbol": "infy"})
    by_category = client.get("/news", params={"category": "Financial Results"})
    no_match = client.get("/news", params={"q": "tata"})

    assert [a["title"] for a in by_q.json()] == ["Infosys Q3 results"]
    assert by_q.json()[0]["sentiment"] == "positive"
    assert len(by_symbol.json()) == 1
    assert len(by_category.json()) == 1
    assert no_match.json() == []


def test_search_news_filters_by_sentiment(client: TestClient, session: Session) -> None:
    _seed_article(session)

    assert len(client.get("/news", params={"sentiment": "positive"}).json()) == 1
    assert client.get("/news", params={"sentiment": "negative"}).json() == []


def test_search_news_rejects_out_of_range_limit(client: TestClient) -> None:
    assert client.get("/news", params={"limit": 0}).status_code == 422


def test_get_article_returns_detail_with_companies(client: TestClient, session: Session) -> None:
    article = _seed_article(session)

    resp = client.get(f"/news/{article.id}")

    assert resp.status_code == 200
    body = resp.json()
    assert body["key_points"] == ["profit up"]
    assert body["market_relevance"] == "high"
    assert body["companies"] == [{"symbol": "INFY", "name": "Infosys Ltd", "confidence": 0.8}]


def test_get_missing_article_returns_404(client: TestClient) -> None:
    resp = client.get("/news/999")

    assert resp.status_code == 404
    assert resp.json()["detail"] == "Article not found"
