from urllib.parse import urlparse

from app.collectors.feed_registry import DEFAULT_FEEDS


def test_default_feed_urls_are_unique_https() -> None:
    urls = [feed["url"] for feed in DEFAULT_FEEDS]

    assert len(urls) == len(set(urls))
    assert all(urlparse(str(url)).scheme == "https" for url in urls)


def test_default_feeds_have_name_category_and_enabled_flag() -> None:
    for feed in DEFAULT_FEEDS:
        assert feed["name"]
        assert feed["category"]
        assert isinstance(feed["enabled"], bool)


def test_default_feeds_ship_disabled() -> None:
    # Automated collection needs NSE's written permission (see docs/DECISIONS.md).
    assert all(feed["enabled"] is False for feed in DEFAULT_FEEDS)
