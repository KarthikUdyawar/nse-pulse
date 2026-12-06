from app.collectors.normalizer import canonicalize_url, normalize_title


def test_canonicalize():
    assert canonicalize_url("https://Example.com/path/") == "https://example.com/path"


def test_normalize_title():
    assert normalize_title("  Hello, World!  ") == "hello world"
