from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.ai.ollama_client import OllamaClient
from app.api.dependencies import get_db
from app.models import FetchLog, NewsArticle, RSSFeed
from sqlalchemy import func

router = APIRouter()


@router.get("/status")
def system_status(db: Session = Depends(get_db)) -> dict:
    feeds = db.query(RSSFeed).all()
    feed_status = [
        {
            "id": f.id,
            "name": f.name,
            "enabled": f.enabled,
            "last_fetched_at": f.last_fetched_at,
            "last_status": f.last_status,
        }
        for f in feeds
    ]
    pending = (
        db.query(func.count(NewsArticle.id))
        .filter_by(processing_status="pending")
        .scalar()
        or 0
    )
    failed = (
        db.query(func.count(NewsArticle.id))
        .filter_by(processing_status="failed")
        .scalar()
        or 0
    )
    last_log = db.query(FetchLog).order_by(FetchLog.started_at.desc()).first()
    last_summary = None
    if last_log:
        last_summary = {
            "feed_id": last_log.feed_id,
            "status": last_log.status,
            "articles_found": last_log.articles_found,
            "articles_inserted": last_log.articles_inserted,
            "duplicates": last_log.duplicates,
            "started_at": last_log.started_at,
            "completed_at": last_log.completed_at,
        }

    ollama = OllamaClient()
    return {
        "feeds": feed_status,
        "pending_ai": pending,
        "failed_ai": failed,
        "ollama_available": ollama.is_available(),
        "last_fetch_summary": last_summary,
    }
