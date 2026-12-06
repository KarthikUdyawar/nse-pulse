# tests/unit/test_parser_timestamp.py
import time
from datetime import UTC, datetime

from app.collectors.parser import normalize_timestamp


def test_published_parsed_becomes_utc_datetime() -> None:
    struct = time.strptime("2026-12-05 10:30:00", "%Y-%m-%d %H:%M:%S")
    entry = {"published_parsed": struct}
    assert normalize_timestamp(entry) == datetime(2026, 12, 5, 10, 30, tzinfo=UTC)


def test_updated_parsed_used_when_published_missing() -> None:
    struct = time.strptime("2026-12-04 08:00:00", "%Y-%m-%d %H:%M:%S")
    entry = {"updated_parsed": struct}
    assert normalize_timestamp(entry) == datetime(2026, 12, 4, 8, 0, tzinfo=UTC)


def test_malformed_published_parsed_falls_back_to_string() -> None:
    entry = {"published_parsed": (2026, 12), "published": "Fri, 04 Dec 2026 08:00:00 +0000"}
    assert normalize_timestamp(entry) == datetime(2026, 12, 4, 8, 0, tzinfo=UTC)
