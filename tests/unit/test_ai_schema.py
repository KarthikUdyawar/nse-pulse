from app.schemas.schemas import AIInsightOutput


def test_valid_insight():
    data = {
        "summary": "Revenue increased",
        "category": "Financial Results",
        "sentiment": "positive",
        "confidence": 0.85,
        "key_points": ["Revenue up"],
        "market_relevance": "Relevant",
    }
    obj = AIInsightOutput.model_validate(data)
    assert obj.sentiment == "positive"
