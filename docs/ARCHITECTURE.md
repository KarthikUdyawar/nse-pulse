# NSE Pulse: Architecture

Describes the code at commit `14ec084`. Items marked **unverified** have not been read in detail yet.

## Processes

| Process    | Entry point                                   | What it does                                                                                                                   |
| ---------- | --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------ |
| API        | `app/main.py` (FastAPI, port 8000)            | Serves REST endpoints. Health and system routes live in `app/api/routes/`.                                                     |
| RSS worker | `app/workers/rss_worker.py`                   | Runs one collection cycle at start, then every `RSS_FETCH_INTERVAL_MINUTES` (APScheduler, `max_instances=1`, `coalesce=True`). |
| AI worker  | `app/workers/ai_worker.py`                    | Loops forever: processes `AI_BATCH_SIZE` pending articles, sleeps 30s. When nothing is pending, tries the daily briefing.      |
| Dashboard  | `app/dashboard/app.py` (Streamlit, port 8501) | **Not covered in this document.**                                                                                              |

All processes share one SQLite file, `data/nse_pulse.db`. Compose mounts `./data` into each container.

## Collector path (RSS worker)

```mermaid
flowchart LR
    A[RSS worker tick] --> B[NewsService.fetch_all_enabled]
    B --> C[NewsService.fetch_feed per enabled feed]
    C --> D[RSSClient.fetch<br/>ETag / Last-Modified, retries]
    D -->|304| Z[log: not_modified]
    D -->|200| E[parser.parse_feed]
    E --> F[parser.extract_entry<br/>normalize_timestamp to UTC]
    F --> G{is_duplicate?<br/>guid, link, title+day}
    G -->|yes| H[count duplicate]
    G -->|no| I[insert NewsArticle<br/>status = pending]
    I --> J[FetchLog + RSSFeed status updated, commit]
```

| Module                            | Responsibility                                                                                                                   |
| --------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| `app/collectors/feed_registry.py` | Default feed list (`DEFAULT_FEEDS`). URLs are **unverified** against NSE terms.                                                  |
| `app/collectors/rss_client.py`    | HTTP fetch with timeouts, conditional GET, and up to 3 attempts on network errors. Reads the full body, then truncates to 10 MB. |
| `app/collectors/parser.py`        | Parses RSS/Atom with feedparser. Converts timestamps to UTC.                                                                     |
| `app/collectors/normalizer.py`    | `canonicalize_url` and `normalize_title` for duplicate checks.                                                                   |
| `app/services/news_service.py`    | Orchestrates collection, dedupe, persistence, and logging.                                                                       |

Failure isolation: `fetch_feed` catches its own exceptions and records them on the `FetchLog` and `RSSFeed`. `fetch_all_enabled` also wraps each feed in a try.

## AI path (AI worker)

```mermaid
flowchart LR
    A[AI worker loop] --> B[InsightService.process_pending_batch]
    B --> C[InsightService.claim_pending]
    C --> D[InsightService.process_article]
    D --> E[classification_service.classify]
    D --> F[sentiment_service.rule_sentiment]
    D --> G[OllamaClient.analyze_article]
    D --> H[write ArticleInsight<br/>status = completed]
    A -->|no pending| I[InsightService.generate_daily_briefing]
    I --> J[OllamaClient.generate_briefing]
```

| Module                                   | Responsibility                                                                              |
| ---------------------------------------- | ------------------------------------------------------------------------------------------- |
| `app/services/classification_service.py` | Rule-based category (`classify`, regex table).                                              |
| `app/services/sentiment_service.py`      | Rule-based sentiment (`rule_sentiment`).                                                    |
| `app/services/company_service.py`        | Matches articles to companies (`identify`, `link_entities`). Called from `process_article`. |
| `app/ai/ollama_client.py`                | Calls the local Ollama HTTP API. `is_available`, `analyze_article`, `generate_briefing`.    |
| `app/ai/prompts.py`                      | Prompt templates.                                                                           |
| `app/ai/schemas.py`                      | Pydantic schema for model output.                                                           |
| `app/services/insight_service.py`        | Claims pending articles, runs analysis, builds overview, trends, and briefings.             |

**Claim atomicity:** `claim_pending` sets rows to `processing` and commits. `with_for_update(skip_locked=True)` is ignored by SQLite, so the claim is not atomic across processes. See Known gaps.

## Data model

Tables in `app/models/models.py`:

- `rss_feeds`: feed registry and last-fetch status. `url` is unique.
- `news_articles`: raw announcements. `guid` is unique. `processing_status` is `pending`, `processing`, `completed`, or `failed`.
- `companies`: symbol mapping. `name` and `symbol` are unique. `aliases` is JSON.
- `article_entities`: article to company links, with confidence. Unique per (article, company).
- `article_insights`: one per article. Category, sentiment, summary, key points, model name.
- `fetch_logs`: one row per feed fetch.
- `daily_briefings`: one row per date, `briefing_date` unique.

## Known gaps

- **Dedupe cost:** `is_duplicate` runs up to three queries per entry, and the title fallback scans a full day. Fine for small feeds, slow for large ones. The title fallback uses a half-open UTC day window.
- **In-batch duplicates:** the session has `autoflush=False`, so `is_duplicate` cannot see articles added earlier in the same feed. The same GUID twice raises `IntegrityError` on commit. Reproduced. Sprint 2, S2-4.
- **Failed commit poisons the session:** the `fetch_feed` error handler does not roll back. `run_collection` shares one session per cycle, so later feeds fail too. Reproduced. Sprint 2, S2-3.
- **RSS client:** `rss_max_retries` is ignored (hardcoded 3). 429 and 5xx are not retried. A body over 10 MB is silently truncated. Sprint 2, S2-1.
- **Malformed body:** `parse_feed` never raises, so an HTML or garbage 200 response is logged as `success` with 0 entries. Sprint 2, S2-2.
- **Lint:** `news_service.py` keeps a `SIM102` per-file ignore until S2-4. `insight_service.py` has a `B023` loop-closure bug (`trending_companies`), tracked in `docs/TODO.md`.
- **Schema changes:** `init_db` uses `create_all`, which does not alter existing tables. No migration tool yet (D-026).
- **CORS:** `app/main.py` allows all origins. Sprint 2, S2-6.
- **SSRF:** feed URLs are not validated. PRD §9.3 requires blocking private and internal addresses. Needed once `POST /feeds` exists.
- **SQLite concurrency:** WAL mode and busy timeout are not set. Three writers share one file. Sprint 2, S2-5.
- **Claim atomicity (AI worker):** `with_for_update(skip_locked=True)` is ignored by SQLite. Safe only while one AI worker runs. PRD §8 requires atomic claiming.
- **Stale jobs:** articles left in `processing` after a crash are never reset to `pending`. PRD §8 requires recovery after restart.
- **Feed URLs:** placeholder until verified against NSE terms. Sprint 2, S2-7.
- **Deployment:** Dockerfile runs as root, installs unpinned packages instead of using `uv.lock`, and has no `HEALTHCHECK`. No CI. See the push gate in `docs/SPRINT_2.md`.
- **Ollama:** the AI worker catches cycle errors and logs them. Retry and availability handling are unverified. Collection is a separate process, so it does not depend on Ollama.
