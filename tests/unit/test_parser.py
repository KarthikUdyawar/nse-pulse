from pathlib import Path

from app.collectors.parser import extract_entry, parse_feed


def test_parse_sample():
    content = (Path(__file__).parent.parent / "fixtures" / "sample_rss.xml").read_text()
    feed = parse_feed(content)
    assert len(feed.entries) == 2
    e0 = extract_entry(feed.entries[0])
    assert "Reliance" in e0["title"]
    assert e0["guid"] == "rel-q2-2024"
    assert e0["published_at"] is not None
