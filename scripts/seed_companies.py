"""Seed NSE company-symbol mapping."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.collectors.feed_registry import DEFAULT_FEEDS
from app.core.database import SessionLocal, init_db
from app.models import Company, RSSFeed

COMPANIES = [
    {
        "name": "Reliance Industries",
        "symbol": "RELIANCE",
        "sector": "Energy",
        "aliases": ["Reliance", "RIL"],
    },
    {"name": "Infosys", "symbol": "INFY", "sector": "IT", "aliases": ["Infosys Limited"]},
    {"name": "HDFC Bank", "symbol": "HDFCBANK", "sector": "Banking", "aliases": ["HDFC"]},
    {
        "name": "Tata Motors",
        "symbol": "TATAMOTORS",
        "sector": "Automobile",
        "aliases": ["Tata Motor"],
    },
    {
        "name": "TCS",
        "symbol": "TCS",
        "sector": "IT",
        "aliases": ["Tata Consultancy", "Tata Consultancy Services"],
    },
    {"name": "ICICI Bank", "symbol": "ICICIBANK", "sector": "Banking", "aliases": ["ICICI"]},
    {"name": "State Bank of India", "symbol": "SBIN", "sector": "Banking", "aliases": ["SBI"]},
    {"name": "Bharti Airtel", "symbol": "BHARTIARTL", "sector": "Telecom", "aliases": ["Airtel"]},
    {"name": "ITC", "symbol": "ITC", "sector": "FMCG", "aliases": []},
    {"name": "Hindustan Unilever", "symbol": "HINDUNILVR", "sector": "FMCG", "aliases": ["HUL"]},
    {
        "name": "Larsen & Toubro",
        "symbol": "LT",
        "sector": "Infrastructure",
        "aliases": ["L&T", "Larsen"],
    },
    {"name": "Axis Bank", "symbol": "AXISBANK", "sector": "Banking", "aliases": []},
    {
        "name": "Kotak Mahindra Bank",
        "symbol": "KOTAKBANK",
        "sector": "Banking",
        "aliases": ["Kotak"],
    },
    {"name": "Bajaj Finance", "symbol": "BAJFINANCE", "sector": "Finance", "aliases": []},
    {"name": "Asian Paints", "symbol": "ASIANPAINT", "sector": "Consumer", "aliases": []},
    {"name": "Maruti Suzuki", "symbol": "MARUTI", "sector": "Automobile", "aliases": ["Maruti"]},
    {
        "name": "Sun Pharmaceutical",
        "symbol": "SUNPHARMA",
        "sector": "Pharma",
        "aliases": ["Sun Pharma"],
    },
    {"name": "Wipro", "symbol": "WIPRO", "sector": "IT", "aliases": []},
    {"name": "HCL Technologies", "symbol": "HCLTECH", "sector": "IT", "aliases": ["HCL"]},
    {
        "name": "UltraTech Cement",
        "symbol": "ULTRACEMCO",
        "sector": "Cement",
        "aliases": ["Ultratech"],
    },
]


def main() -> None:
    init_db()
    session = SessionLocal()
    try:
        for c in COMPANIES:
            existing = session.query(Company).filter_by(symbol=c["symbol"]).first()
            if not existing:
                session.add(Company(**c))
                print(f"Added company: {c['symbol']}")
            else:
                print(f"Exists: {c['symbol']}")

        for f in DEFAULT_FEEDS:
            existing = session.query(RSSFeed).filter_by(url=f["url"]).first()
            if not existing:
                session.add(RSSFeed(**f))
                print(f"Added feed: {f['name']}")
            else:
                print(f"Feed exists: {f['name']}")

        session.commit()
        print("Seed complete.")
    finally:
        session.close()


if __name__ == "__main__":
    main()
