# NSE Pulse: Decision Log

Each entry records one decision: what was chosen, why, and what it costs. Entries marked **Source** trace to the PRD or CLAUDE.md. Entries marked **Sprint** were made during the current sprint.

Status values: `Accepted`, `Deferred`, `Superseded`.

---

## D-001: Python 3.12 with uv

- **Status:** Accepted
- **Source:** PRD §4, `.python-version`, `pyproject.toml`
- **Decision:** Python 3.12+ and uv for dependency management and locking.
- **Consequence:** `uv.lock` is committed. Lockfile changes must be reviewed.

## D-002: SQLite as the only datastore

- **Status:** Accepted
- **Source:** PRD §4.1, §18.9
- **Decision:** SQLite via SQLAlchemy 2.x. No Postgres, Redis, or message broker.
- **Consequence:** Multiple processes share one file. WAL mode is needed and not yet enabled (TODO). Claim atomicity across processes is weaker (see D-010).

## D-003: No RabbitMQ, Redis, or Celery

- **Status:** Accepted
- **Source:** PRD §8
- **Decision:** Job state lives in SQLite. Workers poll the database.
- **Consequence:** Simpler infrastructure. Polling latency is set by worker intervals (15 min for RSS, 30 s for AI).

## D-004: Separate worker processes

- **Status:** Accepted
- **Source:** PRD §4.1, §8; `compose.yaml`
- **Decision:** RSS collection, AI processing, API, and dashboard run as separate processes.
- **Consequence:** A failure in one does not stop the others (PRD §9.1). Each shares the database file, which ties back to D-002.

## D-005: APScheduler for the RSS interval

- **Status:** Accepted
- **Source:** PRD §4; `rss_worker.py`
- **Decision:** `BlockingScheduler` with `max_instances=1` and `coalesce=True`.
- **Consequence:** Overlapping collection cycles are prevented (PRD FR-02).

## D-006: Local Ollama only, no paid AI APIs

- **Status:** Accepted
- **Source:** PRD §2.2, §9.3
- **Decision:** AI runs through a local Ollama HTTP API. No external AI keys.
- **Consequence:** Output quality depends on the local model. Ollama must not be exposed publicly.

## D-007: Rules first, AI second

- **Status:** Accepted
- **Source:** PRD FR-05, §4.1; PRD §18.1
- **Decision:** Deterministic keyword rules classify and score sentiment. Ollama is used only where rules are insufficient.
- **Consequence:** Collection never waits on AI. The rule tables in `classification_service.py` and `sentiment_service.py` are the first place to tune.

## D-008: Collection independent of AI

- **Status:** Accepted
- **Source:** PRD §7 (FR-07), §9.1, §18.5; PRD §18.5
- **Decision:** An Ollama failure must not stop RSS collection.
- **Consequence:** Articles wait in `pending` until AI is available.

## D-009: Duplicate detection priority

- **Status:** Accepted
- **Source:** PRD FR-03
- **Decision:** Check RSS GUID first, then canonical URL, then normalized title plus publication day.
- **Consequence:** The title fallback is the costliest check (full-day scan). Boundary bug is being fixed in sprint item 3.

## D-010: Atomic job claiming

- **Status:** Accepted in the PRD, **not met in code**
- **Source:** PRD §8
- **Decision:** Workers claim pending articles atomically so two workers never process the same article.
- **Consequence:** `with_for_update(skip_locked=True)` is ignored by SQLite, so this is not met across processes. It is safe only with one AI worker. Tracked in TODO and ARCHITECTURE.md.

## D-011: Timestamps stored in UTC

- **Status:** Accepted
- **Source:** PRD §6
- **Decision:** All stored timestamps are UTC. Local display is a dashboard concern.
- **Consequence:** Use `datetime.now(UTC)`. Dedupe day boundaries are UTC days.

## D-012: Pydantic validation on all AI output

- **Status:** Accepted
- **Source:** PRD FR-07, §18.4; PRD §18.4
- **Decision:** Every model response is parsed into a Pydantic schema before it is stored.
- **Consequence:** Invalid output is retried, then rejected. It is never stored raw.

## D-013: No buy/sell or price predictions

- **Status:** Accepted
- **Source:** PRD §2.2, §18.8; PRD §18.8
- **Decision:** Output is research-only. No recommendations or price calls.
- **Consequence:** Prompt rules and the `market_relevance` field must stay free of advice.

## D-014: Docs before features (this sprint)

- **Status:** Accepted
- **Source:** Sprint 1 planning
- **Decision:** `CLAUDE.md`, `ARCHITECTURE.md`, `ROADMAP.md`, and this file are written before new feature work.
- **Consequence:** Docs describe code that was read, not assumed. Gaps are recorded rather than hidden.

## D-015: Test first, with mocked HTTP

- **Status:** Accepted
- **Source:** PRD §10; PRD §18.10
- **Decision:** Every change starts with a failing test. Tests never call live NSE feeds.
- **Consequence:** Fixtures live in `tests/fixtures/`. Sprint 1 tests run in under a second.

## D-016: Lint and type rules

- **Status:** Accepted
- **Source:** `pyproject.toml`; PRD §14.19
- **Decision:** Ruff with `E, F, I, UP, B, SIM` and mypy `--strict`.
- **Consequence:** Mypy is green only for `services` and `collectors` in this sprint. Dashboard and `api/routes` are excluded for now (see D-021).

## D-017: Preserve AI prompt text byte-for-byte during formatting

- **Status:** Accepted
- **Source:** Sprint 1, after a formatter change altered prompt whitespace
- **Decision:** `app/ai/prompts.py` is not reformatted. Its E501 is suppressed with a per-file ignore. The file must stay identical to its committed version unless the prompt is changed on purpose.
- **Consequence:** Prompt changes are reviewed as text changes, never as formatting.

## D-018: Parser timestamp construction

- **Status:** Accepted
- **Source:** Sprint 1, mypy error at `parser.py`
- **Decision:** Build the datetime with `datetime(*parsed[:6]).replace(tzinfo=UTC)`, not with `tzinfo=` alongside star-args.
- **Consequence:** Same runtime value, accepted by mypy. Covered by `test_parser_timestamp.py`.

## D-019: Per-file lint ignores instead of code changes

- **Status:** Accepted
- **Source:** Sprint 1
- **Decision:** `B008` is ignored in `app/api/routes/*.py` (standard FastAPI `Depends`). `E501` is ignored in `app/ai/prompts.py` (D-017).
- **Consequence:** These ignores are visible in `pyproject.toml`. Revisit if the rules change.

## D-020: Explicit schema exports

- **Status:** Accepted
- **Source:** Sprint 1, `F403`
- **Decision:** `app/schemas/__init__.py` lists its exports explicitly, with `__all__`.
- **Consequence:** New schemas must be added to that list to be importable from the package.

## D-021: Strict mypy scope narrowed for now

- **Status:** Superseded by D-025
- **Source:** Sprint 1 decision (Q1)
- **Decision:** Strict mypy covers `services` and `collectors`. `dashboard` and `api/routes` are excluded, with a TODO.
- **Consequence:** Those modules can regress on types until their sprint. Revisit when the dashboard is built.

## D-022: Known lint rules deferred to their tasks

- **Status:** Deferred
- **Source:** Sprint 1
- **Decision:** `SIM102` in `news_service.py` is fixed by hand in item 3 (dedupe), with tests. `B023` in `insight_service.py` is fixed in the insights sprint, with a test.
- **Consequence:** Two per-file ignores remain until those fixes land. Remove them when they do.

## D-023: SSRF guard deferred

- **Status:** Deferred
- **Source:** PRD §9.3
- **Decision:** Feed URL validation is not built this sprint. It is required before `POST /feeds`.
- **Consequence:** Feed URLs are trusted until then. Currently they come only from `DEFAULT_FEEDS`.

## D-024: Repo state

- **Status:** Accepted
- **Source:** Sprint 1
- **Decision:** `.env`, `data/*.db`, and `backup/` are gitignored. `uv.lock` is committed. Commits carry no AI attribution lines unless the owner asks for them.
- **Consequence:** `git ls-files` must show only `.env.example` among env files before the first push.

## D-025: No `dict` or `Any` in app code

- **Status:** Accepted
- **Source:** Owner decision, Sprint 1
- **Decision:** Data crossing a module boundary uses a Pydantic model (API and AI output) or a dataclass (internal). `dict[...]` and `Any` are not used in `app/`. JSON database columns are typed as `list[str]` or a model.
- **Consequence:** Strict mypy covers all of `app/`, including routes and dashboard (supersedes the scope narrowing in D-021). Refactor runs as its own sprint item after item 4, one module per commit.

## D-026: No schema change this sprint

- **Status:** Accepted
- **Source:** Sprint 2 planning
- **Decision:** `guid` already has a database unique constraint (`uq_article_guid`). `link` and title-plus-day stay application-level checks. No unique constraint on `link` yet.
- **Consequence:** `init_db` uses `create_all`, which does not alter existing tables, and there is no migration tool. NSE links may repeat across announcements. Revisit with real feed data and a migration decision. A race on `link` is accepted: the RSS worker runs one cycle at a time (D-005).

## D-027: RSS client retry and size policy

- **Status:** Accepted
- **Source:** Sprint 2 planning; PRD FR-02
- **Decision:** Attempts come from `rss_max_retries`. Timeouts, network errors, 429, and 5xx are retried with exponential backoff. Other 4xx fail at once. A body over 10 MB raises `FeedTooLargeError`. It is never truncated.
- **Consequence:** A truncated document is never treated as a complete feed. `Retry-After` is ignored for now.

## D-028: SQLite WAL and busy timeout

- **Status:** Accepted
- **Source:** Sprint 2 planning; closes the D-002 TODO
- **Decision:** On file-backed SQLite, set `journal_mode=WAL` and a `busy_timeout` in the connection listener in `app/core/database.py`.
- **Consequence:** Three writers share one file with fewer "database is locked" errors. Does not make AI job claiming atomic (D-010).

## D-029: Explicit CORS origins

- **Status:** Accepted
- **Source:** Sprint 2 planning
- **Decision:** `cors_origins` setting, default `http://localhost:8501`. Allowed methods `GET, POST, PATCH`. Allowed header `Content-Type`.
- **Consequence:** The Streamlit dashboard calls the API from the server side, so it is not affected. A browser client on another origin must be added to the setting.

## D-030: Sprint 2 is ingestion only

- **Status:** Accepted
- **Source:** Owner decision, Sprint 2 planning
- **Decision:** Sprint 2 covers the collector path. AI worker claim atomicity and stale-job recovery move to the next sprint.
- **Consequence:** D-010 stays unmet in code until then. Run one AI worker only. An outside review proposed a wider Sprint 2 that included the AI worker, analytics, and API security. This decision narrows it.

## D-031: CI runs verify-only checks

- **Status:** Accepted
- **Source:** Sprint 2 push gate
- **Decision:** CI runs `make check`, which lints, checks format, runs mypy, checks markdown, and runs tests without editing files. `make quality` (which fixes) is for local use.
- **Consequence:** A formatting or lint problem fails CI instead of being fixed silently.

## D-032: No HEALTHCHECK in the image

- **Status:** Accepted
- **Source:** Sprint 2 push gate
- **Decision:** The Dockerfile has no `HEALTHCHECK`. Compose defines the API health check.
- **Consequence:** Workers and the dashboard are not marked unhealthy, since they do not serve port 8000. This deviates from the sprint doc's Dockerfile item.

## D-033: Docker image is pinned and non-root

- **Status:** Accepted
- **Source:** Sprint 2 push gate
- **Decision:** uv is pinned to 0.11.32. Dependencies install from `uv.lock` with `uv sync --frozen --no-dev`. The app runs as uid 1000 (`app`). `/app/data` is the only writable path.
- **Consequence:** The data volume must be writable by uid 1000 on the host. Check with `id -u` on Linux.

## D-034: Compose ports bind to localhost, configurable

- **Status:** Accepted
- **Source:** Sprint 2 push gate ("safe local Docker exposure", S2-6)
- **Decision:** API and dashboard ports publish on `127.0.0.1` only. `API_HOST_PORT` (default 8000) and `DASHBOARD_HOST_PORT` (default 8501) can be overridden.
- **Consequence:** Services outside the laptop cannot reach them. Set `API_HOST_PORT` when another local service holds 8000.

## D-035: Dependency audit gate with a dated ignore

- **Status:** Accepted
- **Source:** Sprint 2 DevSecOps (push gate); `pip-audit` on `uv.lock`
- **Decision:** `make audit` runs `pip-audit` on locked runtime deps and is run in CI. `CVE-2026-137940` (Pillow 13.0.0, via streamlit) is ignored until 2027-01-01 because no fixed version is published and no app code imports PIL. Secret scanning runs in CI with gitleaks. Actions are pinned to tags until SHAs can be verified.
- **Consequence:** The ignore is narrow: only that one ID. Re-check it when Sprint 3 starts. A new CVE fails the gate.
