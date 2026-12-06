"""Replace example/broken feed URLs with current working NSE RSS endpoints."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.collectors.feed_registry import DEFAULT_FEEDS
from app.core.database import SessionLocal, init_db
from app.models import RSSFeed


def main() -> None:
    init_db()
    session = SessionLocal()
    try:
        # Disable old broken example feeds
        old = session.query(RSSFeed).all()
        for f in old:
            # Keep if URL is already a known good one
            good_urls = {d["url"] for d in DEFAULT_FEEDS}
            if f.url not in good_urls:
                print(f"Disabling old feed: {f.name} ({f.url})")
                f.enabled = False

        for d in DEFAULT_FEEDS:
            existing = session.query(RSSFeed).filter_by(url=d["url"]).first()
            if existing:
                existing.name = d["name"]
                existing.category = d["category"]
                existing.enabled = d["enabled"]
                print(f"Updated: {d['name']}")
            else:
                session.add(RSSFeed(**d))
                print(f"Added: {d['name']}")

        session.commit()
        print("\nCurrent enabled feeds:")
        for f in session.query(RSSFeed).filter_by(enabled=True).all():
            print(f"  - {f.name}: {f.url}")
    finally:
        session.close()


if __name__ == "__main__":
    main()
