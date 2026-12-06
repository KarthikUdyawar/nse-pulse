"""Rule-based news classification."""

from __future__ import annotations

import re

CATEGORIES = [
    "Financial Results",
    "Corporate Actions",
    "Dividends",
    "Board Meetings",
    "Mergers and Acquisitions",
    "Fundraising",
    "Management Changes",
    "Insider Trading",
    "Shareholding Pattern",
    "Regulatory",
    "Legal",
    "Business Updates",
    "General Announcements",
]

# Keyword rules (order matters — first match wins)
RULES: list[tuple[str, list[str]]] = [
    (
        "Financial Results",
        [
            r"\bresults?\b",
            r"\bquarterly\b",
            r"\bq[1-4]\b",
            r"\brevenue\b",
            r"\bprofit\b",
            r"\bearnings\b",
            r"\bfy\d{2}\b",
        ],
    ),
    ("Dividends", [r"\bdividend\b", r"\binterim dividend\b", r"\bfinal dividend\b"]),
    ("Board Meetings", [r"\bboard meeting\b", r"\bboard of directors\b"]),
    (
        "Mergers and Acquisitions",
        [r"\bmerger\b", r"\bacquisition\b", r"\btakeover\b", r"\bamalgamation\b"],
    ),
    (
        "Fundraising",
        [
            r"\bqip\b",
            r"\bfpo\b",
            r"\bipo\b",
            r"\bpreferential issue\b",
            r"\braise capital\b",
            r"\bwarrant\b",
        ],
    ),
    (
        "Management Changes",
        [
            r"\bappointment\b",
            r"\bresignation\b",
            r"\bceo\b",
            r"\bcfo\b",
            r"\bmanaging director\b",
            r"\bdirector\b",
        ],
    ),
    ("Insider Trading", [r"\binsider\b", r"\bpit\b", r"\btrading window\b"]),
    ("Shareholding Pattern", [r"\bshareholding pattern\b", r"\bshareholding\b"]),
    ("Corporate Actions", [r"\bstock split\b", r"\bbonus\b", r"\bbuy.?back\b", r"\bright issue\b"]),
    ("Regulatory", [r"\bsebi\b", r"\bnse\b", r"\bregulatory\b", r"\bcompliance\b", r"\bpenalty\b"]),
    ("Legal", [r"\blitigation\b", r"\bcourt\b", r"\blegal\b", r"\bsuit\b"]),
]


def classify(title: str, description: str | None = None) -> tuple[str, float]:
    text = f"{title} {description or ''}".lower()
    for category, patterns in RULES:
        for pat in patterns:
            if re.search(pat, text, re.IGNORECASE):
                return category, 0.85
    return "General Announcements", 0.5
