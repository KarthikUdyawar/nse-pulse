# NSE Pulse — Product Requirements Document

**Project:** NSE Pulse
**Version:** 0.1.0
**Status:** MVP
**Type:** Local-first Market News Intelligence Platform
**Language:** Python 3.12+
**Primary Data Source:** Official NSE RSS feeds
**AI Provider:** Local Ollama
**Database:** SQLite
**Dashboard:** Streamlit

---

# 1. Product Overview

## 1.1 Problem Statement

Stock market participants need to monitor multiple company announcements, corporate actions, financial results, regulatory updates, and other market-related developments.

Manually checking multiple RSS feeds and identifying important announcements is time-consuming.

NSE Pulse aims to solve this problem by automatically collecting NSE RSS announcements, organizing them by company and category, analyzing their sentiment, and presenting actionable research insights through a centralized dashboard.

## 1.2 Product Vision

Build a local-first market intelligence platform that converts raw NSE announcements into structured, searchable, and AI-assisted financial news insights.

## 1.3 Core Workflow

```text
[object Object]
```

---

# 2. Goals and Non-Goals

## 2.1 Goals

- Fetch enabled NSE RSS feeds automatically every 15 minutes.
- Store announcements locally in SQLite.
- Prevent duplicate announcements.
- Identify companies and NSE symbols.
- Categorize announcements.
- Generate positive, negative, and neutral sentiment.
- Generate AI-powered summaries using Ollama.
- Provide company-wise and sector-wise news insights.
- Provide a searchable dashboard.
- Generate daily market intelligence summaries.
- Monitor collector and AI processing health.

## 2.2 Non-Goals

The MVP will NOT:

- Execute stock market orders.
- Generate automated buy/sell recommendations.
- Predict stock prices.
- Provide real-time stock prices.
- Perform technical analysis.
- Connect to ICICI Breeze.
- Require paid AI APIs.
- Implement user authentication or multi-tenancy.
- Send email, WhatsApp, or Telegram notifications.
- Scrape NSE web pages outside permitted interfaces.
- Implement advanced RAG or vector databases.

---

# 3. Target Users

Primary user:

- Individual stock market researchers.
- Retail investors.
- Developers building financial research tools.
- Traders who want centralized company announcement monitoring.

Initial deployment:

Single-user, local machine.

---

# 4. Technology Stack

| Component       | Technology     |
| --------------- | -------------- |
| Language        | Python 3.12+   |
| Package Manager | uv             |
| API Framework   | FastAPI        |
| Dashboard       | Streamlit      |
| RSS Parsing     | feedparser     |
| HTTP Client     | httpx          |
| Scheduler       | APScheduler    |
| Database        | SQLite         |
| Database Access | SQLAlchemy 2.x |
| Validation      | Pydantic       |
| AI              | Ollama         |
| NLP             | spaCy          |
| Data Analysis   | Pandas         |
| Visualization   | Plotly         |
| Testing         | pytest         |
| Code Quality    | Ruff           |
| Type Checking   | mypy           |
| Deployment      | Docker Compose |

## 4.1 Architecture Decisions

- Use FastAPI for application APIs.
- Use Streamlit as the MVP frontend.
- Run the scheduler as a separate worker process.
- Use SQLite for persistence.
- Use Ollama through its local HTTP API.
- Keep AI processing independent of RSS collection.
- Use deterministic Python logic wherever possible.
- Avoid unnecessary infrastructure.

---

# 5. Functional Requirements

## FR-01: RSS Feed Management

The application must maintain a registry of RSS feeds.

Each feed must contain:

- Feed ID.
- Feed name.
- Feed URL.
- Feed category.
- Enabled status.
- Last successful fetch.
- Last fetch status.

Requirements:

- Support multiple RSS feeds.
- Allow enabling/disabling individual feeds.
- Support adding new feeds through configuration or database records.
- Validate feed URLs.
- Handle unavailable feeds gracefully.

Important:

Use only officially available and permitted RSS endpoints.

Do not assume that public RSS availability automatically grants permission for automated collection. Verify NSE terms and applicable usage restrictions before enabling scheduled collection.

## FR-02: Scheduled RSS Collection

The collector must:

- Execute every 15 minutes.
- Fetch all enabled feeds.
- Parse RSS and Atom formats.
- Extract available article metadata.
- Normalize timestamps to UTC.
- Handle individual feed failures without stopping the entire collection.
- Record fetch execution details.

Extract:

- Title.
- Description.
- Link.
- GUID.
- Published timestamp.
- Updated timestamp, if available.
- Feed ID.
- Category.

HTTP requirements:

- Use request timeouts.
- Support ETag.
- Support Last-Modified.
- Implement bounded retries.
- Use exponential backoff.
- Avoid unnecessary requests.

The scheduler must not execute overlapping collection jobs.

## FR-03: News Storage

Persist collected announcements in SQLite.

Each announcement should retain its original content.

The system must:

- Store newly discovered announcements.
- Prevent duplicates.
- Preserve historical records.
- Record the first-seen timestamp.
- Record the original publication timestamp.
- Track processing status.

Duplicate detection priority:

1. RSS GUID.
2. Canonical article URL.
3. Normalized title + publication timestamp as fallback.

## FR-04: Company Identification

Identify companies mentioned in announcements.

Maintain a local NSE company-symbol mapping.

Example:

| Company             | Symbol     | Sector     |
| ------------------- | ---------- | ---------- |
| Reliance Industries | RELIANCE   | Energy     |
| Infosys             | INFY       | IT         |
| HDFC Bank           | HDFCBANK   | Banking    |
| Tata Motors         | TATAMOTORS | Automobile |

Requirements:

- Match company names.
- Match NSE symbols.
- Support aliases.
- Support multiple companies per announcement.
- Store company-news relationships separately.

Important:

Do not assume that every company name appearing in an announcement represents an NSE-listed company.

Use confidence scores for ambiguous entity matches.

## FR-05: News Classification

Classify announcements into predefined categories.

Initial categories:

- Financial Results.
- Corporate Actions.
- Dividends.
- Board Meetings.
- Mergers and Acquisitions.
- Fundraising.
- Management Changes.
- Insider Trading.
- Shareholding Pattern.
- Regulatory.
- Legal.
- Business Updates.
- General Announcements.

Classification approach:

1. Deterministic keyword/rule matching.
2. Ollama classification when rules are insufficient.
3. Store the classification result and confidence.

## FR-06: Sentiment Analysis

Analyze the potential sentiment of announcements.

Supported values:

- Positive.
- Negative.
- Neutral.
- Uncertain.

Example:

| Announcement                       | Sentiment        |
| ---------------------------------- | ---------------- |
| Company reports higher profits     | Positive         |
| Company reports significant losses | Negative         |
| Company announces board meeting    | Neutral          |
| Company receives regulatory notice | Requires context |

Requirements:

- Store sentiment separately from original news.
- Include confidence scores.
- Include a short explanation.
- Support uncertain classifications.
- Never interpret sentiment as a guaranteed stock-price movement.

## FR-07: AI Summarization

Use Ollama for local AI processing.

Requirements:

- Connect to an existing Ollama instance.
- Configure the model through environment variables.
- Generate concise announcement summaries.
- Extract key points.
- Explain potential market relevance.
- Return structured JSON.
- Validate model output using Pydantic.
- Retry invalid responses with a bounded retry policy.
- Record model name and processing timestamp.

Suggested environment variables:

```env
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3:8b
OLLAMA_TIMEOUT=90
```

AI output schema:

```json
[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object],[object Object]
```

AI processing rules:

- Do not invent financial figures.
- Do not invent company announcements.
- Do not generate unsupported conclusions.
- Preserve uncertainty.
- Do not generate buy/sell recommendations.
- Always retain a reference to the original announcement.

If Ollama is unavailable, collection must continue normally.

AI processing should resume when the service becomes available.

## FR-08: Trending Companies

Identify companies receiving the most announcement coverage.

Calculate:

- Announcement count today.
- Announcement count over the last seven days.
- Announcement count over the last 30 days.
- Category distribution.
- Sentiment distribution.

Trending companies must be based on announcement activity, not assumed market performance.

## FR-09: Market Intelligence Summary

Generate daily market intelligence summaries.

The summary should include:

- Important announcements.
- Major corporate actions.
- Financial results.
- Regulatory developments.
- Most mentioned companies.
- Sector-wise developments.
- Positive and negative news distribution.

Use Ollama to summarize already-collected and processed announcements.

Avoid sending the entire historical database to the model.

Use a bounded collection of relevant announcements.

## FR-10: Dashboard

Build an interactive Streamlit dashboard.

### Page 1: Market Overview

Display:

- Total announcements today.
- Total announcements this week.
- Positive announcements.
- Negative announcements.
- Neutral announcements.
- Most mentioned companies.
- Latest announcements.
- Latest AI market briefing.

### Page 2: News Explorer

Features:

- Search by title.
- Search by company.
- Filter by NSE symbol.
- Filter by category.
- Filter by sentiment.
- Filter by date.
- Sort by publication time.
- Open original announcement.

### Page 3: Company Intelligence

Display:

- Company name.
- NSE symbol.
- Sector.
- Announcement history.
- Sentiment distribution.
- Category distribution.
- Recent AI summaries.

### Page 4: Sector Intelligence

Display:

- Sector-wise announcement count.
- Sector-wise sentiment distribution.
- Most mentioned companies.
- Important sector announcements.

### Page 5: Corporate Actions

Display announcements related to:

- Dividends.
- Stock splits.
- Bonus issues.
- Buybacks.
- Board meetings.
- Financial results.

### Page 6: System Monitoring

Display:

- Feed status.
- Last successful fetch.
- Last fetch duration.
- Articles fetched.
- Duplicate articles.
- Failed requests.
- Pending AI processing.
- Failed AI processing.
- Ollama availability.

---

# 6. Database Design

Use SQLAlchemy 2.x models.

## 6.1 rss_feeds

| Column          | Type             |
| --------------- | ---------------- |
| id              | Integer          |
| name            | String           |
| url             | String           |
| category        | String           |
| enabled         | Boolean          |
| etag            | String, nullable |
| last_modified   | String, nullable |
| last_fetched_at | DateTime         |
| last_status     | String           |

## 6.2 news_articles

| Column            | Type             |
| ----------------- | ---------------- |
| id                | Integer          |
| feed_id           | Foreign Key      |
| guid              | String, nullable |
| title             | String           |
| description       | Text             |
| link              | String           |
| published_at      | DateTime         |
| first_seen_at     | DateTime         |
| processing_status | String           |

## 6.3 companies

| Column  | Type    |
| ------- | ------- |
| id      | Integer |
| name    | String  |
| symbol  | String  |
| sector  | String  |
| aliases | JSON    |

## 6.4 article_entities

| Column     | Type        |
| ---------- | ----------- |
| id         | Integer     |
| article_id | Foreign Key |
| company_id | Foreign Key |
| confidence | Float       |

## 6.5 article_insights

| Column           | Type        |
| ---------------- | ----------- |
| id               | Integer     |
| article_id       | Foreign Key |
| category         | String      |
| sentiment        | String      |
| confidence       | Float       |
| summary          | Text        |
| key_points       | JSON        |
| market_relevance | Text        |
| model_name       | String      |
| processed_at     | DateTime    |

## 6.6 fetch_logs

| Column            | Type        |
| ----------------- | ----------- |
| id                | Integer     |
| feed_id           | Foreign Key |
| started_at        | DateTime    |
| completed_at      | DateTime    |
| status            | String      |
| articles_found    | Integer     |
| articles_inserted | Integer     |
| duplicates        | Integer     |
| error_message     | Text        |

## 6.7 daily_briefings

| Column           | Type     |
| ---------------- | -------- |
| id               | Integer  |
| briefing_date    | Date     |
| summary          | Text     |
| key_developments | JSON     |
| generated_at     | DateTime |
| model_name       | String   |

Database requirements:

- Enable SQLite foreign keys.
- Add indexes for frequently queried columns.
- Use transactions.
- Enforce uniqueness for feed/article identifiers.
- Store timestamps in UTC.
- Use SQLAlchemy sessions with explicit lifecycle management.

---

# 7. API Requirements

FastAPI must expose the following endpoints.

| Method | Endpoint                  | Purpose                  |
| ------ | ------------------------- | ------------------------ |
| GET    | /health                   | Application health       |
| GET    | /feeds                    | List RSS feeds           |
| POST   | /feeds                    | Add feed                 |
| PATCH  | /feeds/{id}               | Update feed              |
| POST   | /feeds/{id}/fetch         | Manually fetch feed      |
| GET    | /news                     | Search announcements     |
| GET    | /news/{id}                | Get announcement details |
| GET    | /companies                | List companies           |
| GET    | /companies/{symbol}       | Company intelligence     |
| GET    | /insights/overview        | Market overview          |
| GET    | /insights/trending        | Trending companies       |
| GET    | /insights/sectors         | Sector intelligence      |
| GET    | /insights/briefing        | Daily market briefing    |
| POST   | /insights/process-pending | Process pending insights |
| GET    | /system/status            | Collector and AI status  |

API requirements:

- Pydantic request and response schemas.
- Consistent error responses.
- Pagination for news endpoints.
- Query parameter validation.
- OpenAPI documentation.
- Proper HTTP status codes.

---

# 8. Background Processing

Keep collection and AI processing separate.

Recommended processes:

```text
[object Object]
```

For the MVP:

- Use SQLite as the persistent job state.
- Implement atomic job claiming.
- Prevent multiple workers from processing the same article.
- Use bounded AI processing batches.
- Recover pending jobs after application restarts.
- Implement retry limits.
- Never block RSS collection while Ollama processes articles.

Do not introduce RabbitMQ, Redis, or Celery for this MVP.

---

# 9. Non-Functional Requirements

## 9.1 Reliability

- One failed RSS feed must not stop other feeds.
- One failed AI operation must not stop collection.
- Jobs must survive application restarts.
- Duplicate announcements must not be stored.
- All failures must be logged.

## 9.2 Performance

- Dashboard queries should use database indexes.
- News listing must support pagination.
- AI processing must happen asynchronously.
- RSS fetching must use bounded concurrency.
- Avoid unnecessary LLM requests.

## 9.3 Security

- No external AI API keys.
- Validate RSS URLs against SSRF risks.
- Block localhost, private IP ranges, and internal network targets for user-configured feed URLs.
- Use environment variables for configuration.
- Do not expose Ollama publicly.
- Do not execute downloaded RSS content.
- Limit downloaded response sizes.
- Avoid logging sensitive environment variables.

## 9.4 Maintainability

- Follow routes/services/repositories separation.
- Use type hints.
- Use Pydantic for data validation.
- Use dependency injection where appropriate.
- Keep business logic out of API routes.
- Keep Streamlit UI separate from backend logic.

---

# 10. Testing Requirements

Use pytest.

## Unit Tests

Test:

- RSS parsing.
- Timestamp normalization.
- Duplicate detection.
- Article normalization.
- Company identification.
- Category classification.
- Sentiment validation.
- AI response validation.
- Trending calculations.

## Integration Tests

Test:

- SQLite persistence.
- RSS collector with mocked HTTP responses.
- Feed failure handling.
- Scheduler execution.
- API endpoints.
- AI worker job claiming.
- Job recovery after restart.
- Ollama failure handling.

## Dashboard Tests

Test critical data-processing functions independently from Streamlit UI.

## Test Rules

- Never depend on live NSE RSS feeds in normal automated tests.
- Use local RSS/XML fixtures.
- Mock Ollama HTTP responses.
- Include failure scenarios.
- Include duplicate and malformed feed scenarios.
- Aim for at least 80% test coverage.

---

# 11. Project Structure

```text
[object Object]
```

---

# 12. Environment Configuration

Provide `.env.example`.

```env
APP_NAME=NSE Pulse
APP_ENV=development
LOG_LEVEL=INFO

DATABASE_URL=sqlite:///./data/nse_pulse.db

RSS_FETCH_INTERVAL_MINUTES=15
RSS_REQUEST_TIMEOUT=30
RSS_MAX_RETRIES=3
RSS_MAX_CONCURRENCY=5

OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3:8b
OLLAMA_TIMEOUT=90

AI_BATCH_SIZE=5
AI_MAX_RETRIES=3

DASHBOARD_PORT=8501
API_PORT=8000
```

Feed URLs should be configured separately from application logic.

Do not hardcode unverified RSS endpoints.

---

# 13. Docker Deployment

Use Docker Compose.

Required services:

1. API.
2. RSS worker.
3. AI worker.
4. Streamlit dashboard.

Requirements:

- Mount SQLite data directory.
- Persist database between restarts.
- Support connection to host Ollama.
- Provide health checks.
- Use restart policies.
- Avoid baking model files into images.
- Keep services on an internal Docker network where possible.

Ollama should run separately on the host or as an optional service.

The application must remain functional without Ollama, although AI features will be unavailable.

---

# 14. Acceptance Criteria

The MVP is complete when:

1. The application starts through Docker Compose.
2. FastAPI health endpoint returns healthy.
3. Streamlit dashboard loads.
4. Enabled RSS feeds are collected every 15 minutes.
5. Individual feed failures are handled independently.
6. RSS announcements are stored in SQLite.
7. Duplicate announcements are rejected.
8. Historical announcements remain accessible.
9. Company names and NSE symbols can be identified.
10. Announcements are categorized.
11. Sentiment analysis works.
12. Ollama generates validated summaries.
13. AI failures do not interrupt RSS collection.
14. Trending companies are calculated.
15. Daily market briefing can be generated.
16. News can be searched and filtered.
17. System monitoring displays feed and worker health.
18. Automated tests pass.
19. Ruff and mypy checks pass.
20. The application can recover pending work after restart.

---

# 15. Development Strategy

This is a one-shot MVP, but implementation should follow small, testable slices.

## Slice 1: Project Foundation

- Initialize uv project.
- Configure Ruff and mypy.
- Configure pytest.
- Set up SQLite.
- Create SQLAlchemy models.
- Implement health endpoint.

## Slice 2: RSS Collection

- Implement feed registry.
- Implement RSS client.
- Implement RSS parser.
- Implement article normalization.
- Implement duplicate detection.
- Implement persistence.
- Implement scheduler.

## Slice 3: Company Intelligence

- Create NSE company-symbol mapping.
- Implement company identification.
- Implement category classification.
- Implement article-company relationships.

## Slice 4: AI Intelligence

- Implement Ollama client.
- Implement structured prompts.
- Implement sentiment analysis.
- Implement summarization.
- Implement persistent AI job processing.
- Implement failure recovery.

## Slice 5: Dashboard

- Market overview.
- News explorer.
- Company intelligence.
- Sector intelligence.
- Corporate actions.
- System monitoring.

## Slice 6: Insights

- Trending companies.
- Daily market briefing.
- Sector-wise aggregation.
- Sentiment distribution.

## Slice 7: Deployment and Verification

- Dockerfile.
- Docker Compose.
- Persistent storage.
- Health checks.
- Integration tests.
- End-to-end verification.

---

# 16. MVP Definition of Done

The project is considered complete when I can execute:

```bash
[object Object],[object Object]
```

And access:

```text
[object Object]
```

The application should automatically:

1. Fetch enabled NSE RSS feeds.
2. Store new announcements.
3. Identify related companies.
4. Process announcements using Ollama.
5. Generate market intelligence insights.
6. Display everything through the dashboard.

The system must continue collecting announcements even if Ollama is unavailable.

---

# 17. Future Roadmap (Out of MVP)

Potential future extensions:

- SEBI announcements.
- BSE announcements.
- Company investor-relations RSS feeds.
- Google News RSS as an additional discovery source, subject to its applicable terms.
- Stock price integration through ICICI Breeze.
- News versus stock-price movement correlation.
- Historical sentiment analysis.
- Unusual announcement activity detection.
- Telegram notifications.
- Personalized company watchlists.
- Advanced RAG over historical announcements.
- AETHER integration.

---

# 18. Product Principles

1. **Data first, AI second:** Never depend on AI for collecting or preserving original announcements.
2. **Local first:** Prefer local infrastructure and open-source dependencies.
3. **Deterministic where possible:** Use Python and SQL for calculations.
4. **AI with validation:** Every AI response must pass schema validation.
5. **Fail independently:** Collection, AI processing, and dashboard must be isolated.
6. **Historical preservation:** Never discard original announcements.
7. **No false financial claims:** Distinguish reported facts from AI interpretations.
8. **No autonomous trading:** This is a research and intelligence platform, not a trading bot.
9. **Smallest correct implementation:** Avoid unnecessary abstraction and infrastructure.
10. **Test first:** Every major feature must have automated tests.

---

**End of PRD**
