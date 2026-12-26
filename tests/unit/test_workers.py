"""Characterization tests for worker loops (Sprint 2 coverage slice 3).

Loops are stopped by making the stubbed sleep raise. Services are stubbed.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from typing import Any

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registers tables)
from app.core.database import Base
from app.services.insight_service import InsightService
from app.services.news_service import NewsService
from app.workers import ai_worker, rss_worker


class _Stop(Exception):
    """Raised by the fake sleep to leave an infinite loop."""


@pytest.fixture
def session_factory(monkeypatch: pytest.MonkeyPatch) -> Iterator[sessionmaker[Session]]:
    eng = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(eng)
    factory = sessionmaker(bind=eng, autoflush=False, expire_on_commit=False)
    monkeypatch.setattr(ai_worker, "SessionLocal", factory)
    monkeypatch.setattr(rss_worker, "SessionLocal", factory)
    yield factory
    eng.dispose()


@pytest.fixture
def sleeps(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    calls: list[float] = []

    def fake_sleep(seconds: float) -> None:
        calls.append(seconds)
        raise _Stop

    monkeypatch.setattr(ai_worker.time, "sleep", fake_sleep)
    return calls


def test_process_loop_processes_batch_and_sleeps_30s(
    monkeypatch: pytest.MonkeyPatch, sleeps: list[float], session_factory: Any
) -> None:
    seen: dict[str, Any] = {}

    def fake_batch(self: InsightService, batch_size: int = 5) -> int:
        seen["batch_size"] = batch_size
        return 2

    briefed: list[bool] = []
    monkeypatch.setattr(InsightService, "process_pending_batch", fake_batch)
    monkeypatch.setattr(
        InsightService, "generate_daily_briefing", lambda self, *a, **k: briefed.append(True)
    )

    with pytest.raises(_Stop):
        ai_worker.process_loop()

    assert seen["batch_size"] == ai_worker.get_settings().ai_batch_size
    assert briefed == []
    assert sleeps == [30]


def test_process_loop_builds_briefing_when_nothing_pending(
    monkeypatch: pytest.MonkeyPatch, sleeps: list[float], session_factory: Any
) -> None:
    briefed: list[bool] = []
    monkeypatch.setattr(InsightService, "process_pending_batch", lambda self, batch_size=5: 0)
    monkeypatch.setattr(
        InsightService, "generate_daily_briefing", lambda self, *a, **k: briefed.append(True)
    )

    with pytest.raises(_Stop):
        ai_worker.process_loop()

    assert briefed == [True]
    assert sleeps == [30]


def test_process_loop_survives_cycle_error(
    monkeypatch: pytest.MonkeyPatch,
    sleeps: list[float],
    session_factory: Any,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def boom(self: InsightService, batch_size: int = 5) -> int:
        raise RuntimeError("db down")

    monkeypatch.setattr(InsightService, "process_pending_batch", boom)

    with caplog.at_level(logging.ERROR), pytest.raises(_Stop):
        ai_worker.process_loop()

    assert sleeps == [30]
    assert "AI worker cycle error" in caplog.text


def test_run_collection_fetches_enabled_feeds(
    monkeypatch: pytest.MonkeyPatch,
    session_factory: Any,
    caplog: pytest.LogCaptureFixture,
) -> None:
    calls: list[bool] = []

    def fake_fetch(self: NewsService) -> list[object]:
        calls.append(True)
        return [object(), object()]

    monkeypatch.setattr(NewsService, "fetch_all_enabled", fake_fetch)

    with caplog.at_level(logging.INFO):
        rss_worker.run_collection()

    assert calls == [True]
    assert "2 feeds processed" in caplog.text


def test_run_collection_logs_and_swallows_errors(
    monkeypatch: pytest.MonkeyPatch,
    session_factory: Any,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def boom(self: NewsService) -> list[object]:
        raise RuntimeError("network down")

    monkeypatch.setattr(NewsService, "fetch_all_enabled", boom)

    with caplog.at_level(logging.ERROR):
        rss_worker.run_collection()

    assert "Collection cycle failed" in caplog.text
