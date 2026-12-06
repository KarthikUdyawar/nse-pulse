"""Pydantic schemas for API and AI validation."""

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


# --- Feed ---
class FeedBase(BaseModel):
    name: str
    url: str
    category: str = "general"
    enabled: bool = True


class FeedCreate(FeedBase):
    pass


class FeedUpdate(BaseModel):
    name: str | None = None
    url: str | None = None
    category: str | None = None
    enabled: bool | None = None


class FeedOut(FeedBase):
    id: int
    etag: str | None = None
    last_modified: str | None = None
    last_fetched_at: datetime | None = None
    last_status: str | None = None

    model_config = {"from_attributes": True}


# --- Article ---
class ArticleOut(BaseModel):
    id: int
    feed_id: int
    guid: str | None = None
    title: str
    description: str | None = None
    link: str
    published_at: datetime | None = None
    first_seen_at: datetime
    processing_status: str
    category: str | None = None
    sentiment: str | None = None
    summary: str | None = None

    model_config = {"from_attributes": True}


class ArticleDetail(ArticleOut):
    key_points: list[str] | None = None
    market_relevance: str | None = None
    companies: list[dict[str, Any]] = []


# --- Company ---
class CompanyOut(BaseModel):
    id: int
    name: str
    symbol: str
    sector: str | None = None
    aliases: list[str] | None = None

    model_config = {"from_attributes": True}


# --- Insights ---
class OverviewOut(BaseModel):
    total_today: int
    total_week: int
    positive: int
    negative: int
    neutral: int
    uncertain: int
    most_mentioned: list[dict[str, Any]]
    latest_articles: list[ArticleOut]
    latest_briefing: str | None = None


class TrendingCompany(BaseModel):
    symbol: str
    name: str
    sector: str | None
    count_today: int
    count_7d: int
    count_30d: int
    sentiment_dist: dict[str, int]
    category_dist: dict[str, int]


class SectorInsight(BaseModel):
    sector: str
    announcement_count: int
    sentiment_dist: dict[str, int]
    top_companies: list[dict[str, Any]]


class BriefingOut(BaseModel):
    briefing_date: date
    summary: str
    key_developments: list[str] | None = None
    generated_at: datetime
    model_name: str | None = None

    model_config = {"from_attributes": True}


class SystemStatus(BaseModel):
    feeds: list[dict[str, Any]]
    pending_ai: int
    failed_ai: int
    ollama_available: bool
    last_fetch_summary: dict[str, Any] | None = None


# --- AI Output Schema ---
class AIInsightOutput(BaseModel):
    summary: str = Field(..., description="Concise announcement summary")
    category: str = Field(..., description="Classification category")
    sentiment: str = Field(..., description="positive|negative|neutral|uncertain")
    confidence: float = Field(..., ge=0.0, le=1.0)
    key_points: list[str] = Field(default_factory=list)
    market_relevance: str = Field(default="")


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
