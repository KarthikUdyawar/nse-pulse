from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import get_db
from app.models import ArticleEntity, ArticleInsight, Company, NewsArticle
from app.schemas.schemas import CompanyOut

router = APIRouter()


@router.get("", response_model=List[CompanyOut])
def list_companies(db: Session = Depends(get_db)) -> list:
    return db.query(Company).order_by(Company.symbol).all()


@router.get("/{symbol}")
def company_intelligence(symbol: str, db: Session = Depends(get_db)) -> dict:
    company = db.query(Company).filter_by(symbol=symbol.upper()).first()
    if not company:
        raise HTTPException(404, "Company not found")

    entities = (
        db.query(ArticleEntity)
        .options(
            joinedload(ArticleEntity.article).joinedload(NewsArticle.insight)
        )
        .filter_by(company_id=company.id)
        .all()
    )
    articles = []
    sent_dist: dict[str, int] = {}
    cat_dist: dict[str, int] = {}
    for e in entities:
        a = e.article
        insight = a.insight
        articles.append(
            {
                "id": a.id,
                "title": a.title,
                "published_at": a.published_at,
                "link": a.link,
                "category": insight.category if insight else None,
                "sentiment": insight.sentiment if insight else None,
                "summary": insight.summary if insight else None,
            }
        )
        if insight and insight.sentiment:
            sent_dist[insight.sentiment] = sent_dist.get(insight.sentiment, 0) + 1
        if insight and insight.category:
            cat_dist[insight.category] = cat_dist.get(insight.category, 0) + 1

    articles.sort(key=lambda x: x["published_at"] or "", reverse=True)

    return {
        "company": CompanyOut.model_validate(company),
        "announcement_count": len(articles),
        "sentiment_distribution": sent_dist,
        "category_distribution": cat_dist,
        "articles": articles[:50],
    }
