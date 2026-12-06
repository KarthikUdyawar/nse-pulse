from app.services.sentiment_service import rule_sentiment


def test_positive():
    s, c = rule_sentiment("Company reports record profit and strong growth")
    assert s == "positive"


def test_negative():
    s, c = rule_sentiment("Company reports significant loss and penalty")
    assert s == "negative"


def test_neutral():
    s, c = rule_sentiment("Board meeting scheduled for next week")
    assert s == "neutral"
