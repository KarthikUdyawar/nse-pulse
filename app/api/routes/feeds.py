from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.models import RSSFeed
from app.schemas.schemas import FeedCreate, FeedOut, FeedUpdate, FetchResultOut
from app.services.news_service import NewsService

router = APIRouter()


@router.get("", response_model=list[FeedOut])
def list_feeds(db: Session = Depends(get_db)) -> list[RSSFeed]:
    return db.query(RSSFeed).all()


@router.post("", response_model=FeedOut, status_code=201)
def create_feed(payload: FeedCreate, db: Session = Depends(get_db)) -> RSSFeed:
    existing = db.query(RSSFeed).filter_by(url=payload.url).first()
    if existing:
        raise HTTPException(400, "Feed URL already exists")
    feed = RSSFeed(**payload.model_dump())
    db.add(feed)
    db.commit()
    db.refresh(feed)
    return feed


@router.patch("/{feed_id}", response_model=FeedOut)
def update_feed(feed_id: int, payload: FeedUpdate, db: Session = Depends(get_db)) -> RSSFeed:
    feed = db.get(RSSFeed, feed_id)
    if not feed:
        raise HTTPException(404, "Feed not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(feed, k, v)
    db.commit()
    db.refresh(feed)
    return feed


@router.post("/{feed_id}/fetch", response_model=FetchResultOut)
def manual_fetch(feed_id: int, db: Session = Depends(get_db)) -> FetchResultOut:
    feed = db.get(RSSFeed, feed_id)
    if not feed:
        raise HTTPException(404, "Feed not found")
    svc = NewsService(db)
    log = svc.fetch_feed(feed)
    return FetchResultOut(
        status=log.status,
        articles_found=log.articles_found,
        articles_inserted=log.articles_inserted,
        duplicates=log.duplicates,
        error=log.error_message,
    )
