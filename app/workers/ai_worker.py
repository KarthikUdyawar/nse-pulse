"""AI processing worker — polls for pending articles."""

from __future__ import annotations

import logging
import time

from app.core.config import get_settings
from app.core.database import SessionLocal, init_db
from app.core.logging import setup_logging
from app.services.insight_service import InsightService

logger = logging.getLogger(__name__)


def process_loop() -> None:
    settings = get_settings()
    batch = settings.ai_batch_size
    while True:
        session = SessionLocal()
        try:
            svc = InsightService(session)
            n = svc.process_pending_batch(batch_size=batch)
            if n:
                logger.info("Processed %d articles", n)
            else:
                # Also try daily briefing once a day
                svc.generate_daily_briefing()
        except Exception:
            logger.exception("AI worker cycle error")
        finally:
            session.close()
        time.sleep(30)  # poll every 30s


def main() -> None:
    setup_logging()
    init_db()
    logger.info("Starting AI worker")
    process_loop()


if __name__ == "__main__":
    main()
