"""Prompt templates for Ollama."""

SUMMARY_PROMPT = """You are a financial news analyst for the Indian stock market (NSE).
Analyze the following company announcement and return ONLY valid JSON matching this schema:

{{
  "summary": "1-2 sentence factual summary",
  "category": "one of: Financial Results, Corporate Actions, Dividends, Board Meetings, Mergers and Acquisitions, Fundraising, Management Changes, Insider Trading, Shareholding Pattern, Regulatory, Legal, Business Updates, General Announcements",
  "sentiment": "positive|negative|neutral|uncertain",
  "confidence": 0.0 to 1.0,
  "key_points": ["point1", "point2"],
  "market_relevance": "brief note on potential market relevance without price predictions"
}}

Rules:
- Do not invent financial figures or facts not present in the text.
- Do not generate buy/sell recommendations.
- Preserve uncertainty when information is incomplete.
- Return ONLY the JSON object, no markdown fences or extra text.

Title: {title}

Description:
{description}
"""

BRIEFING_PROMPT = """You are a market intelligence analyst for the Indian stock market (NSE).
Based on the following list of recent announcements, produce a concise daily market intelligence summary.

Return ONLY valid JSON:
{{
  "summary": "2-4 paragraph overview of key market developments",
  "key_developments": ["development 1", "development 2", ...]
}}

Rules:
- Focus on facts from the provided announcements.
- Do not invent numbers or events.
- Do not give investment advice.
- Highlight major corporate actions, results, and regulatory news.

Announcements:
{announcements}
"""
