# NSE Pulse: Sprint 2 Plan

**Goal:** a feed failure, a bad response, or a duplicate never corrupts or stalls collection, and tests prove it.

Scope is the collector path only (RSS client, `NewsService`, SQLite settings). AI worker recovery is out of scope (see D-030). Every item starts with a failing test (D-015). Tests use `httpx.MockTransport` and a temp SQLite database, never live NSE.

**Status (2026-12-26):** S2-1 to S2-6 done. Push gate done. 84 tests pass, coverage 91.5% (gate 80%), measured on laptop. S2-7 blocked on NSE written permission. README pass done in sandbox.

Baseline at sprint start (historical): `main` at `14ec084`, 18 tests passing, ruff clean, `.env` untracked (only `.env.example`).

## Baseline gaps (repo-devsecops)

Found by reading the code at `14ec084`. Two were reproduced.

| Gap                                                                                                                               | Evidence                                                                          | Plan                                  |
| --------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------- | ------------------------------------- |
| Same GUID twice in one feed raises `IntegrityError` on commit (session has `autoflush=False`, so `is_duplicate` misses the first) | Reproduced                                                                        | S2-4                                  |
| `fetch_feed` error handler never rolls back, so the shared session is poisoned and every later feed in the cycle fails            | Reproduced (`PendingRollbackError`). `run_collection` uses one session per cycle. | S2-3                                  |
| `rss_max_retries` setting ignored (hardcoded 3). 429 and 5xx never retried. Oversize body silently truncated to 10 MB.            | `rss_client.py`                                                                   | S2-1                                  |
| Malformed or HTML body with HTTP 200 is logged as `success` with 0 entries (`parse_feed` never raises)                            | `parser.py`                                                                       | S2-2                                  |
| No WAL, no busy timeout, three writers on one file                                                                                | `database.py`                                                                     | S2-5                                  |
| CORS `*`                                                                                                                          | `main.py`                                                                         | S2-6                                  |
| Feed URLs unverified against NSE terms                                                                                            | `feed_registry.py`                                                                | S2-7                                  |
| No CI. Dockerfile: root user, unpinned `pip install`, no `HEALTHCHECK`. Compose never run.                                        | `.github/` absent, `Dockerfile`                                                   | Push gate (not test-first, see below) |

## Items

### S2-1: RSS client retry and size policy (done)

- T1: `RSSClient` accepts a transport and a zero backoff for tests. Test: a mock transport counts calls.
- T2: attempts come from `settings.rss_max_retries`. Test: setting 2 gives 2 calls on repeated 503.
- T3: 429 and 5xx are retried, then raise. Other 4xx fail on the first call. Test each.
- T4: timeout then 200 succeeds on retry.
- T5: 304 returns empty content and keeps the old ETag and Last-Modified.
- T6: stream the body and stop past 10 MB. Raise `FeedTooLargeError`. Never truncate. Test with an 11 MB body.

### S2-2: `fetch_feed` paths with mocked client (done)

- T1: 200 with fixture inserts rows, `FetchLog.status = success`, counts correct.
- T2: 304 sets `not_modified`, stores ETag, inserts nothing.
- T3: client raises, so log `error`, `feed.last_status = error`, message stored.
- T4: HTTP 200 with a body that has no entries and a parse error is `error`, not `success`.
- T5: entry without title or link is skipped, not counted as inserted.

### S2-3: Failure isolation (done)

- T1: after a failed commit in `fetch_feed`, the session is usable (roll back in the handler). Test fails today.
- T2: `fetch_all_enabled` with three feeds where feed 2 raises: feeds 1 and 3 are stored, three logs exist. Test fails today.

### S2-4: In-batch and racing duplicates (done)

- T1: same GUID twice in one feed gives one row, one duplicate, status `success`. Fails today.
- T2: same link, no GUID, twice in one feed gives one row.
- T3: same normalized title and day twice in one feed gives one row.
- T4: flush each article inside `begin_nested()`. On `IntegrityError`, count a duplicate and continue.
- T5: remove the `SIM102` per-file ignore if lint passes without it (D-022).

### S2-5: SQLite WAL and busy timeout (done)

- T1: on a file database, `PRAGMA journal_mode` is `wal` and `PRAGMA busy_timeout` is set.
- T2: two sessions on one file: one writes while the other reads without error.
- T3: set both pragmas in the existing `connect` listener. Skip for in-memory URLs.

### S2-6: Explicit CORS origins (done)

- T1: add `cors_origins` setting, default `http://localhost:8501`, comma-separated in `.env.example`.
- T2: preflight from an allowed origin gets `access-control-allow-origin`. From another origin it does not.
- T3: methods `GET, POST, PATCH`, header `Content-Type` only.

### S2-7: Verified feed URLs (needs you)

- You: read NSE terms of use. Confirm which RSS endpoints permit automated collection.
- T1: test that every `DEFAULT_FEEDS` URL is unique and `https`.
- T2: replace placeholder URLs in `feed_registry.py`. Update the README note.
- Blocked on the terms check. Start it on day one, in parallel.

## Execution order

```mermaid
flowchart LR
    S7[S2-7 terms check, you] -.parallel.-> END
    S1[S2-1 client] --> S2[S2-2 fetch_feed paths]
    S2 --> S3[S2-3 isolation]
    S3 --> S4[S2-4 duplicates]
    S4 --> S5[S2-5 WAL]
    S5 --> S6[S2-6 CORS]
    S6 --> PG[Push gate]
    S7 --> PG
    PG --> END[Push branch]
```

Why this order: S2-1 adds the injectable transport that S2-2 uses. S2-2 pins current behavior before S2-3 and S2-4 change it. S2-5 and S2-6 are independent and small, so they go last.

## Push gate (not sprint items)

Checked by command, not test-first. Do these before pushing the branch.

- `make check` exits 0 (pre-commit hooks, then pytest with the 80% coverage gate). Done on laptop.
- `git ls-files | grep -E '(^|/)\.env'` prints only `.env.example`.
- `docker compose up --build` starts all four services and `/health` returns healthy.
- Dockerfile: non-root user, `uv sync --frozen --no-dev`, pinned uv. Done. No `HEALTHCHECK` in the image: compose already checks the API, and an image check would mark workers and dashboard unhealthy.
- Minimal CI running `make check` and `make audit`. Done: `.github/workflows/ci.yml`. Note: `make check` now runs pre-commit, which can rewrite files and fail the run (D-037). D-031 is superseded in practice; status change pending owner confirmation.

## Flagged: too big or unclear

- **AI worker claim atomicity and stale `processing` recovery.** Needs new columns, so it needs a migration decision. Next sprint (D-030).
- **Unique constraint on `link`.** Not this sprint (D-026). `create_all` does not alter an existing database, there is no migration tool, and NSE links may repeat across announcements. Decide with real feed data from S2-7.
- **SSRF guard.** Needed only with `POST /feeds`. Deferred (D-023).
- **`Retry-After` handling and `rss_max_concurrency`.** Setting exists, unused. Not needed for correctness yet.
- **Analytics N+1 and `B023`.** Real, but not collection. Insights sprint.
- **Dashboard pages.** Not started. Out of goal.

## Done when

- All seven items green, plus the push gate.
- `make quality` exits 0.
- `docs/ROADMAP.md`, `docs/ARCHITECTURE.md` Known gaps and `docs/TODO.md` match the code.
