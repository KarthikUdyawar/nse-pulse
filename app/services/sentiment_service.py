"""Simple rule-based sentiment (fallback when AI unavailable)."""

from __future__ import annotations

import re

POSITIVE = [
    r"\bprofit\b",
    r"\bgrowth\b",
    r"\bincrease\b",
    r"\bhigher\b",
    r"\brecord\b",
    r"\bstrong\b",
    r"\bpositive\b",
    r"\bapprove[d]?\b",
    r"\bdividend\b",
]
NEGATIVE = [
    r"\bloss\b",
    r"\bdecline\b",
    r"\bdecrease\b",
    r"\blower\b",
    r"\bpenalty\b",
    r"\bfine\b",
    r"\bdefault\b",
    r"\bnegative\b",
    r"\binvestigation\b",
    r"\bsuspend\b",
]


def rule_sentiment(title: str, description: str | None = None) -> tuple[str, float]:
    text = f"{title} {description or ''}".lower()
    pos = sum(1 for p in POSITIVE if re.search(p, text))
    neg = sum(1 for p in NEGATIVE if re.search(p, text))
    if pos > neg and pos > 0:
        return "positive", min(0.6 + 0.1 * pos, 0.9)
    if neg > pos and neg > 0:
        return "negative", min(0.6 + 0.1 * neg, 0.9)
    return "neutral", 0.5
