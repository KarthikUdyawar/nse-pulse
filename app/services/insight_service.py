"""AI insight processing and aggregation."""
from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.ai.ollama_client import OllamaClient
from app.models import ArticleEntity, ArticleInsight, Company, DailyBriefing, NewsArticle
from app.services.classification_service import classify
from app.services.company_service import CompanyService
from app.services.sentiment_service import rule_sentiment

logger = logging.getLogger(__name__)


class InsightService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.ollama = OllamaClient()
        self.company_svc = CompanyService(session)

    def claim_pending(self, batch_size: int = 5) -> list[NewsArticle]:
        """Atomically claim pending articles for processing."""
        articles = (
            self.session.query(NewsArticle)
            .filter_by(processing_status="pending")
            .order_by(NewsArticle.first_seen_at.asc())
            .limit(batch_size)
            .with_for_update(skip_locked=True)
            .all()
        )
        for a in articles:
            a.processing_status = "processing"
        self.session.commit()
        return articles

    def process_article(self, article: NewsArticle) -> bool:
        """Process a single article: entities, classification, sentiment, AI summary."""
        try:
            # Company linking
            self.company_svc.link_entities(article)

            # Rule-based classification & sentiment (always)
            category, cat_conf = classify(article.title, article.description)
            sentiment, sent_conf = rule_sentiment(article.title, article.description)

            summary = None
            key_points: list[str] = []
            market_relevance = ""
            conf = min(cat_conf, sent_conf)
            model_name = None

            if self.ollama.is_available():
                try:
                    ai = self.ollama.analyze_article(article.title, article.description or "")
                    summary = ai.summary
                    category = ai.category or category
                    sentiment = ai.sentiment or sentiment
                    conf = ai.confidence
                    key_points = ai.key_points or []
                    market_relevance = ai.market_relevance or ""
                    model_name = self.ollama.model
                except Exception:
                    logger.exception("Ollama analysis failed for article %s", article.id)

            insight = (
                self.session.query(ArticleInsight).filter_by(article_id=article.id).first()
            )
            if not insight:
                insight = ArticleInsight(article_id=article.id)
                self.session.add(insight)

            insight.category = category
            insight.sentiment = sentiment
            insight.confidence = conf
            insight.summary = summary or article.title
            insight.key_points = key_points
            insight.market_relevance = market_relevance
            insight.model_name = model_name
            insight.processed_at = datetime.now(timezone.utc)

            article.processing_status = "completed"
            self.session.commit()
            return True
        except Exception:
            logger.exception("Failed processing article %s", article.id)
            article.processing_status = "failed"
            self.session.commit()
            return False

    def process_pending_batch(self, batch_size: int = 5) -> int:
        articles = self.claim_pending(batch_size)
        success = 0
        for a in articles:
            if self.process_article(a):
                success += 1
        return success

    def get_overview(self) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_start = today_start - timedelta(days=7)

        total_today = (
            self.session.query(func.count(NewsArticle.id))
            .filter(NewsArticle.first_seen_at >= today_start)
            .scalar()
            or 0
        )
        total_week = (
            self.session.query(func.count(NewsArticle.id))
            .filter(NewsArticle.first_seen_at >= week_start)
            .scalar()
            or 0
        )

        def sentiment_count(s: str) -> int:
            return (
                self.session.query(func.count(ArticleInsight.id))
                .filter(ArticleInsight.sentiment == s)
                .scalar()
                or 0
            )

        most_mentioned = (
            self.session.query(Company.symbol, Company.name, func.count(ArticleEntity.id).label("cnt"))
            .join(ArticleEntity)
            .group_by(Company.id)
            .order_by(func.count(ArticleEntity.id).desc())
            .limit(10)
            .all()
        )

        latest = (
            self.session.query(NewsArticle)
            .options(joinedload(NewsArticle.insight))
            .order_by(NewsArticle.published_at.desc().nullslast(), NewsArticle.first_seen_at.desc())
            .limit(20)
            .all()
        )

        briefing = (
            self.session.query(DailyBriefing)
            .order_by(DailyBriefing.briefing_date.desc())
            .first()
        )

        return {
            "total_today": total_today,
            "total_week": total_week,
            "positive": sentiment_count("positive"),
            "negative": sentiment_count("negative"),
            "neutral": sentiment_count("neutral"),
            "uncertain": sentiment_count("uncertain"),
            "most_mentioned": [
                {"symbol": s, "name": n, "count": c} for s, n, c in most_mentioned
            ],
            "latest_articles": latest,
            "latest_briefing": briefing.summary if briefing else None,
        }

    def trending_companies(self) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        d7 = today - timedelta(days=7)
        d30 = today - timedelta(days=30)

        companies = self.session.query(Company).all()
        result = []
        for c in companies:
            def count_since(since: datetime) -> int:
                return (
                    self.session.query(func.count(ArticleEntity.id))
                    .join(NewsArticle)
                    .filter(
                        ArticleEntity.company_id == c.id,
                        NewsArticle.first_seen_at >= since,
                    )
                    .scalar()
                    or 0
                )

            ct = count_since(today)
            c7 = count_since(d7)
            c30 = count_since(d30)
            if c30 == 0:
                continue

            # Sentiment / category dist
            insights = (
                self.session.query(ArticleInsight)
                .join(NewsArticle)
                .join(ArticleEntity)
                .filter(ArticleEntity.company_id == c.id)
                .all()
            )
            sent_dist: dict[str, int] = {}
            cat_dist: dict[str, int] = {}
            for i in insights:
                if i.sentiment:
                    sent_dist[i.sentiment] = sent_dist.get(i.sentiment, 0) + 1
                if i.category:
                    cat_dist[i.category] = cat_dist.get(i.category, 0) + 1

            result.append(
                {
                    "symbol": c.symbol,
                    "name": c.name,
                    "sector": c.sector,
                    "count_today": ct,
                    "count_7d": c7,
                    "count_30d": c30,
                    "sentiment_dist": sent_dist,
                    "category_dist": cat_dist,
                }
            )
        result.sort(key=lambda x: x["count_7d"], reverse=True)
        return result[:20]

    def generate_daily_briefing(self, target_date: Optional[date] = None) -> Optional[DailyBriefing]:
        target = target_date or date.today()
        existing = self.session.query(DailyBriefing).filter_by(briefing_date=target).first()
        if existing:
            return existing

        start = datetime.combine(target, datetime.min.time()).replace(tzinfo=timezone.utc)
        end = start + timedelta(days=1)
        articles = (
            self.session.query(NewsArticle)
            .options(joinedload(NewsArticle.insight))
            .filter(NewsArticle.first_seen_at >= start, NewsArticle.first_seen_at < end)
            .order_by(NewsArticle.published_at.desc().nullslast())
            .limit(40)
            .all()
        )
        if not articles:
            return None

        if not self.ollama.is_available():
            # Fallback deterministic summary
            lines = [f"- {a.title}" for a in articles[:15]]
            summary = f"Daily briefing for {target}:\n" + "\n".join(lines)
            briefing = DailyBriefing(
                briefing_date=target,
                summary=summary,
                key_developments=[a.title for a in articles[:10]],
                model_name="rule-based",
            )
            self.session.add(briefing)
            self.session.commit()
            return briefing

        text = "\n".join(
            f"- [{a.insight.category if a.insight else 'N/A'}] {a.title}" for a in articles
        )
        try:
            data = self.ollama.generate_briefing(text)
            briefing = DailyBriefing(
                briefing_date=target,
                summary=data.get("summary", ""),
                key_developments=data.get("key_developments", []),
                model_name=self.ollama.model,
            )
            self.session.add(briefing)
            self.session.commit()
            return briefing
        except Exception:
            logger.exception("Briefing generation failed")
            return None
