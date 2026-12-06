"""RSS collection worker with APScheduler."""
from __future__ import annotations

import logging
import time

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import get_settings
from app.core.database import SessionLocal, init_db
from app.core.logging import setup_logging
from app.services.news_service import NewsService

logger = logging.getLogger(__name__)


def run_collection() -> None:
    session = SessionLocal()
    try:
        svc = NewsService(session)
        logs = svc.fetch_all_enabled()
        logger.info("Collection cycle complete: %d feeds processed", len(logs))
    except Exception:
        logger.exception("Collection cycle failed")
    finally:
        session.close()


def main() -> None:
    setup_logging()
    init_db()
    settings = get_settings()
    interval = settings.rss_fetch_interval_minutes
    logger.info("Starting RSS worker (interval=%d min)", interval)

    # Run once immediately
    run_collection()

    scheduler = BlockingScheduler()
    scheduler.add_job(
        run_collection,
        trigger=IntervalTrigger(minutes=interval),
        id="rss_collect",
        max_instances=1,
        coalesce=True,
        replace_existing=True,
    )
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("RSS worker stopped")


if __name__ == "__main__":
    main()
