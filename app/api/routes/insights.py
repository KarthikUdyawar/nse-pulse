from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.core.config import get_settings
from app.models import DailyBriefing
from app.schemas.schemas import BriefingOut, OverviewOut, TrendingCompany
from app.services.insight_service import InsightService

router = APIRouter()


@router.get("/overview")
def market_overview(db: Session = Depends(get_db)) -> dict:
    svc = InsightService(db)
    data = svc.get_overview()
    # Serialize articles lightly
    latest = []
    for a in data["latest_articles"]:
        item = {
            "id": a.id,
            "title": a.title,
            "link": a.link,
            "published_at": a.published_at,
            "processing_status": a.processing_status,
            "category": a.insight.category if a.insight else None,
            "sentiment": a.insight.sentiment if a.insight else None,
            "summary": a.insight.summary if a.insight else None,
        }
        latest.append(item)
    data["latest_articles"] = latest
    return data


@router.get("/trending")
def trending(db: Session = Depends(get_db)) -> list:
    svc = InsightService(db)
    return svc.trending_companies()


@router.get("/sectors")
def sectors(db: Session = Depends(get_db)) -> list:
    from collections import defaultdict

    from sqlalchemy import func

    from app.models import ArticleEntity, ArticleInsight, Company, NewsArticle

    rows = (
        db.query(
            Company.sector,
            func.count(ArticleEntity.id),
            ArticleInsight.sentiment,
        )
        .join(ArticleEntity, ArticleEntity.company_id == Company.id)
        .join(NewsArticle, NewsArticle.id == ArticleEntity.article_id)
        .outerjoin(ArticleInsight, ArticleInsight.article_id == NewsArticle.id)
        .filter(Company.sector.isnot(None))
        .group_by(Company.sector, ArticleInsight.sentiment)
        .all()
    )
    sector_map: dict = defaultdict(lambda: {"announcement_count": 0, "sentiment_dist": {}})
    for sector, cnt, sentiment in rows:
        if not sector:
            continue
        sector_map[sector]["announcement_count"] += cnt
        if sentiment:
            sector_map[sector]["sentiment_dist"][sentiment] = (
                sector_map[sector]["sentiment_dist"].get(sentiment, 0) + cnt
            )

    # Top companies per sector
    result = []
    for sector, data in sector_map.items():
        top = (
            db.query(Company.symbol, Company.name, func.count(ArticleEntity.id).label("c"))
            .join(ArticleEntity)
            .filter(Company.sector == sector)
            .group_by(Company.id)
            .order_by(func.count(ArticleEntity.id).desc())
            .limit(5)
            .all()
        )
        result.append(
            {
                "sector": sector,
                "announcement_count": data["announcement_count"],
                "sentiment_dist": data["sentiment_dist"],
                "top_companies": [{"symbol": s, "name": n, "count": c} for s, n, c in top],
            }
        )
    result.sort(key=lambda x: x["announcement_count"], reverse=True)
    return result


@router.get("/briefing", response_model=BriefingOut)
def daily_briefing(db: Session = Depends(get_db)) -> DailyBriefing:
    from fastapi import HTTPException

    briefing = (
        db.query(DailyBriefing).order_by(DailyBriefing.briefing_date.desc()).first()
    )
    if not briefing:
        raise HTTPException(404, "No briefing available yet")
    return briefing


@router.post("/process-pending")
def process_pending(db: Session = Depends(get_db)) -> dict:
    settings = get_settings()
    svc = InsightService(db)
    n = svc.process_pending_batch(batch_size=settings.ai_batch_size)
    return {"processed": n}
