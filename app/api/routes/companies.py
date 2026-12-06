from collections import Counter
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import get_db
from app.models import ArticleEntity, Company, NewsArticle
from app.schemas.schemas import (
    CategoryCount,
    CompanyArticle,
    CompanyDetail,
    CompanyOut,
    SentimentCounts,
)

router = APIRouter()


@router.get("", response_model=list[CompanyOut])
def list_companies(db: Session = Depends(get_db)) -> list[Company]:
    return db.query(Company).order_by(Company.symbol).all()


@router.get("/{symbol}", response_model=CompanyDetail)
def company_intelligence(symbol: str, db: Session = Depends(get_db)) -> CompanyDetail:
    company = db.query(Company).filter_by(symbol=symbol.upper()).first()
    if not company:
        raise HTTPException(404, "Company not found")

    entities = (
        db.query(ArticleEntity)
        .options(joinedload(ArticleEntity.article).joinedload(NewsArticle.insight))
        .filter_by(company_id=company.id)
        .all()
    )
    articles: list[CompanyArticle] = []
    for e in entities:
        a = e.article
        insight = a.insight
        articles.append(
            CompanyArticle(
                id=a.id,
                title=a.title,
                published_at=a.published_at,
                link=a.link,
                category=insight.category if insight else None,
                sentiment=insight.sentiment if insight else None,
                summary=insight.summary if insight else None,
            )
        )

    insights = [e.article.insight for e in entities if e.article.insight is not None]
    sentiments = [i.sentiment for i in insights if i.sentiment]
    categories = Counter(i.category for i in insights if i.category)

    articles.sort(key=lambda x: x.published_at or datetime.min.replace(tzinfo=UTC), reverse=True)

    return CompanyDetail(
        company=CompanyOut.model_validate(company),
        announcement_count=len(articles),
        sentiment_distribution=SentimentCounts(
            positive=sentiments.count("positive"),
            negative=sentiments.count("negative"),
            neutral=sentiments.count("neutral"),
            uncertain=sentiments.count("uncertain"),
        ),
        category_distribution=[
            CategoryCount(category=k, count=v) for k, v in categories.most_common()
        ],
        articles=articles[:50],
    )
