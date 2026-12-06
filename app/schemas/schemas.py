"""Pydantic schemas for API and AI validation."""

from datetime import date, datetime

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


class CompanyRef(BaseModel):
    symbol: str
    name: str
    confidence: float


class ArticleDetail(ArticleOut):
    key_points: list[str] | None = None
    market_relevance: str | None = None
    companies: list[CompanyRef] = []


# --- Company ---
class CompanyOut(BaseModel):
    id: int
    name: str
    symbol: str
    sector: str | None = None
    aliases: list[str] | None = None

    model_config = {"from_attributes": True}


class SentimentCounts(BaseModel):
    positive: int = 0
    negative: int = 0
    neutral: int = 0
    uncertain: int = 0


class CategoryCount(BaseModel):
    category: str
    count: int


class MentionedCompany(BaseModel):
    symbol: str
    name: str
    count: int


class CompanyArticle(BaseModel):
    id: int
    title: str
    published_at: datetime | None = None
    link: str
    category: str | None = None
    sentiment: str | None = None
    summary: str | None = None


class CompanyDetail(BaseModel):
    company: CompanyOut
    announcement_count: int
    sentiment_distribution: SentimentCounts
    category_distribution: list[CategoryCount]
    articles: list[CompanyArticle]


class FetchResultOut(BaseModel):
    status: str
    articles_found: int
    articles_inserted: int
    duplicates: int
    error: str | None = None


class ProcessResultOut(BaseModel):
    processed: int


# --- Insights ---
class OverviewOut(BaseModel):
    total_today: int
    total_week: int
    positive: int
    negative: int
    neutral: int
    uncertain: int
    most_mentioned: list[MentionedCompany]
    latest_articles: list[ArticleOut]
    latest_briefing: str | None = None


class TrendingCompany(BaseModel):
    symbol: str
    name: str
    sector: str | None
    count_today: int
    count_7d: int
    count_30d: int
    sentiment_dist: SentimentCounts
    category_dist: list[CategoryCount]


class SectorInsight(BaseModel):
    sector: str
    announcement_count: int
    sentiment_dist: SentimentCounts
    top_companies: list[MentionedCompany]


class BriefingOut(BaseModel):
    briefing_date: date
    summary: str
    key_developments: list[str] | None = None
    generated_at: datetime
    model_name: str | None = None

    model_config = {"from_attributes": True}


class HealthOut(BaseModel):
    status: str
    service: str


class FeedStatus(BaseModel):
    id: int
    name: str
    enabled: bool
    last_fetched_at: datetime | None = None
    last_status: str | None = None


class FetchSummary(BaseModel):
    feed_id: int
    status: str
    articles_found: int
    articles_inserted: int
    duplicates: int
    started_at: datetime
    completed_at: datetime | None = None


class SystemStatus(BaseModel):
    feeds: list[FeedStatus]
    pending_ai: int
    failed_ai: int
    ollama_available: bool
    last_fetch_summary: FetchSummary | None = None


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
