"""SQLite file databases run in WAL mode with an explicit busy timeout (Sprint 2, S2-5)."""

import sqlite3
from pathlib import Path

from sqlalchemy.orm import Session

from app import models  # noqa: F401  (registers tables)
from app.core.database import Base, make_engine
from app.models import RSSFeed


def test_file_database_uses_wal_and_busy_timeout(tmp_path: Path) -> None:
    eng = make_engine(f"sqlite:///{tmp_path / 'pulse.db'}")
    with eng.connect() as conn:
        assert conn.exec_driver_sql("PRAGMA journal_mode").scalar() == "wal"
        assert conn.exec_driver_sql("PRAGMA busy_timeout").scalar() == 5000
        assert conn.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
    eng.dispose()


def test_writer_commits_while_a_reader_holds_a_snapshot(tmp_path: Path) -> None:
    path = tmp_path / "pulse.db"
    eng = make_engine(f"sqlite:///{path}")
    Base.metadata.create_all(eng)

    reader = sqlite3.connect(path)
    reader.execute("BEGIN")
    reader.execute("SELECT count(*) FROM rss_feeds").fetchall()  # keeps a read snapshot open
    try:
        with Session(eng) as s:
            s.add(RSSFeed(name="writer", url="https://feed.test/w.xml"))
            s.commit()  # without WAL this blocks on the reader and fails with "database is locked"
    finally:
        reader.rollback()
        reader.close()

    with Session(eng) as s:
        assert s.query(RSSFeed).count() == 1
    eng.dispose()
