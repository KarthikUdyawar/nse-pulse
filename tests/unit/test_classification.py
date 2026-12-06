from app.services.classification_service import classify


def test_financial_results():
    cat, conf = classify("Company reports Q2 financial results", "Revenue up 20%")
    assert cat == "Financial Results"
    assert conf > 0.5


def test_dividend():
    cat, conf = classify("Board declares interim dividend", "")
    assert cat == "Dividends"


def test_general():
    cat, conf = classify("Company update on operations", "")
    assert cat == "General Announcements"
