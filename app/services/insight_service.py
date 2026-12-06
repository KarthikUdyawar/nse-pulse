"""AI insight processing and aggregation."""

from __future__ import annotations

import logging
from collections import Counter
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.ai.ollama_client import OllamaClient
from app.models import ArticleEntity, ArticleInsight, Company, DailyBriefing, NewsArticle
from app.schemas.schemas import (
    ArticleOut,
    CategoryCount,
    MentionedCompany,
    OverviewOut,
    SectorInsight,
    SentimentCounts,
    TrendingCompany,
)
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

            insight = self.session.query(ArticleInsight).filter_by(article_id=article.id).first()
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
            insight.processed_at = datetime.now(UTC)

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

    def _to_article_out(self, article: NewsArticle) -> ArticleOut:
        out = ArticleOut.model_validate(article)
        if article.insight:
            out.category = article.insight.category
            out.sentiment = article.insight.sentiment
            out.summary = article.insight.summary
        return out

    @staticmethod
    def _weighted(pairs: list[tuple[str | None, int]], label: str) -> int:
        return sum(n for s, n in pairs if s == label)

    def get_overview(self) -> OverviewOut:
        now = datetime.now(UTC)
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
            self.session.query(
                Company.symbol, Company.name, func.count(ArticleEntity.id).label("cnt")
            )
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
            self.session.query(DailyBriefing).order_by(DailyBriefing.briefing_date.desc()).first()
        )

        return OverviewOut(
            total_today=total_today,
            total_week=total_week,
            positive=sentiment_count("positive"),
            negative=sentiment_count("negative"),
            neutral=sentiment_count("neutral"),
            uncertain=sentiment_count("uncertain"),
            most_mentioned=[
                MentionedCompany(symbol=s, name=n, count=c) for s, n, c in most_mentioned
            ],
            latest_articles=[self._to_article_out(a) for a in latest],
            latest_briefing=briefing.summary if briefing else None,
        )

    def trending_companies(self) -> list[TrendingCompany]:
        now = datetime.now(UTC)
        today = now.replace(hour=0, minute=0, second=0, microsecond=0)
        d7 = today - timedelta(days=7)
        d30 = today - timedelta(days=30)

        companies = self.session.query(Company).all()
        result: list[TrendingCompany] = []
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
            sentiments = [i.sentiment for i in insights if i.sentiment]
            categories = Counter(i.category for i in insights if i.category)
            result.append(
                TrendingCompany(
                    symbol=c.symbol,
                    name=c.name,
                    sector=c.sector,
                    count_today=ct,
                    count_7d=c7,
                    count_30d=c30,
                    sentiment_dist=SentimentCounts(
                        positive=sentiments.count("positive"),
                        negative=sentiments.count("negative"),
                        neutral=sentiments.count("neutral"),
                        uncertain=sentiments.count("uncertain"),
                    ),
                    category_dist=[
                        CategoryCount(category=k, count=v) for k, v in categories.most_common()
                    ],
                )
            )
        result.sort(key=lambda x: x.count_7d, reverse=True)
        return result[:20]

    def sector_insights(self) -> list[SectorInsight]:
        rows = (
            self.session.query(
                Company.sector,
                ArticleInsight.sentiment,
                func.count(ArticleEntity.id),
            )
            .join(ArticleEntity, ArticleEntity.company_id == Company.id)
            .join(NewsArticle, NewsArticle.id == ArticleEntity.article_id)
            .outerjoin(ArticleInsight, ArticleInsight.article_id == NewsArticle.id)
            .filter(Company.sector.isnot(None))
            .group_by(Company.sector, ArticleInsight.sentiment)
            .all()
        )
        totals: Counter[str] = Counter()
        sentiment_rows: list[tuple[str, str | None, int]] = []
        for sector, sentiment, cnt in rows:
            if not sector:
                continue
            totals[sector] += cnt
            sentiment_rows.append((sector, sentiment, cnt))

        result: list[SectorInsight] = []
        for sector, total in totals.most_common():
            pairs = [(s, n) for sec, s, n in sentiment_rows if sec == sector]
            top = (
                self.session.query(
                    Company.symbol, Company.name, func.count(ArticleEntity.id).label("c")
                )
                .join(ArticleEntity)
                .filter(Company.sector == sector)
                .group_by(Company.id)
                .order_by(func.count(ArticleEntity.id).desc())
                .limit(5)
                .all()
            )
            result.append(
                SectorInsight(
                    sector=sector,
                    announcement_count=total,
                    sentiment_dist=SentimentCounts(
                        positive=self._weighted(pairs, "positive"),
                        negative=self._weighted(pairs, "negative"),
                        neutral=self._weighted(pairs, "neutral"),
                        uncertain=self._weighted(pairs, "uncertain"),
                    ),
                    top_companies=[MentionedCompany(symbol=s, name=n, count=c) for s, n, c in top],
                )
            )
        return result

    def generate_daily_briefing(self, target_date: date | None = None) -> DailyBriefing | None:
        target = target_date or date.today()
        existing = self.session.query(DailyBriefing).filter_by(briefing_date=target).first()
        if existing:
            return existing

        start = datetime.combine(target, datetime.min.time()).replace(tzinfo=UTC)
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
                summary=data.summary,
                key_developments=data.key_developments,
                model_name=self.ollama.model,
            )
            self.session.add(briefing)
            self.session.commit()
            return briefing
        except Exception:
            logger.exception("Briefing generation failed")
            return None
