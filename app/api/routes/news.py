from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import get_db
from app.models import ArticleEntity, ArticleInsight, NewsArticle
from app.schemas.schemas import ArticleDetail, ArticleOut

router = APIRouter()


@router.get("", response_model=List[ArticleOut])
def search_news(
    q: Optional[str] = None,
    symbol: Optional[str] = None,
    category: Optional[str] = None,
    sentiment: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list:
    query = db.query(NewsArticle).options(joinedload(NewsArticle.insight))
    if q:
        query = query.filter(NewsArticle.title.ilike(f"%{q}%"))
    if category:
        query = query.join(ArticleInsight).filter(ArticleInsight.category == category)
    if sentiment:
        query = query.join(ArticleInsight, isouter=True).filter(ArticleInsight.sentiment == sentiment)
    if symbol:
        from app.models import Company
        query = (
            query.join(ArticleEntity)
            .join(Company)
            .filter(Company.symbol == symbol.upper())
        )
    articles = (
        query.order_by(NewsArticle.published_at.desc().nullslast(), NewsArticle.first_seen_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    result = []
    for a in articles:
        out = ArticleOut.model_validate(a)
        if a.insight:
            out.category = a.insight.category
            out.sentiment = a.insight.sentiment
            out.summary = a.insight.summary
        result.append(out)
    return result


@router.get("/{article_id}", response_model=ArticleDetail)
def get_article(article_id: int, db: Session = Depends(get_db)) -> ArticleDetail:
    article = (
        db.query(NewsArticle)
        .options(joinedload(NewsArticle.insight), joinedload(NewsArticle.entities).joinedload(ArticleEntity.company))
        .filter_by(id=article_id)
        .first()
    )
    if not article:
        raise HTTPException(404, "Article not found")
    out = ArticleDetail.model_validate(article)
    if article.insight:
        out.category = article.insight.category
        out.sentiment = article.insight.sentiment
        out.summary = article.insight.summary
        out.key_points = article.insight.key_points
        out.market_relevance = article.insight.market_relevance
    out.companies = [
        {"symbol": e.company.symbol, "name": e.company.name, "confidence": e.confidence}
        for e in article.entities
    ]
    return out
