"""Default NSE RSS feed registry.

Source: publicly listed NSE RSS endpoints (nsearchives.nseindia.com).
All feeds ship disabled. Automated collection needs NSE's written permission
(see docs/DECISIONS.md). Enable a feed only after that permission is confirmed.
"""

from __future__ import annotations

DEFAULT_FEEDS = [
    {
        "name": "NSE Corporate Announcements",
        "url": "https://nsearchives.nseindia.com/content/RSS/Online_announcements.xml",
        "category": "announcements",
        "enabled": False,
    },
    {
        "name": "NSE Board Meetings",
        "url": "https://nsearchives.nseindia.com/content/RSS/Board_Meetings.xml",
        "category": "board_meetings",
        "enabled": False,
    },
    {
        "name": "NSE Corporate Actions",
        "url": "https://nsearchives.nseindia.com/content/RSS/Corporate_action.xml",
        "category": "corporate_actions",
        "enabled": False,
    },
    {
        "name": "NSE Financial Results",
        "url": "https://nsearchives.nseindia.com/content/RSS/Financial_Results.xml",
        "category": "financial_results",
        "enabled": False,
    },
    {
        "name": "NSE Shareholding Pattern",
        "url": "https://nsearchives.nseindia.com/content/RSS/Shareholding_Pattern.xml",
        "category": "shareholding",
        "enabled": False,
    },
    {
        "name": "NSE Circulars",
        "url": "https://nsearchives.nseindia.com/content/RSS/Circulars.xml",
        "category": "circulars",
        "enabled": False,
    },
    {
        "name": "NSE Daily Buyback",
        "url": "https://nsearchives.nseindia.com/content/RSS/Daily_Buyback.xml",
        "category": "buyback",
        "enabled": False,
    },
    {
        "name": "NSE Annual Reports",
        "url": "https://nsearchives.nseindia.com/content/RSS/Annual_Reports.xml",
        "category": "annual_reports",
        "enabled": False,
    },
]
