# NSE Pulse: Roadmap

Status is based on the code at commit `6243d34`, plus the uncommitted Sprint 2 changes. "Partial" means the code exists but has known gaps listed in `docs/ARCHITECTURE.md`. Dates are not set; sprints are ordered, not timed.

## Sprint 1: Foundation and docs (done)

Lint and config cleanup, parser timestamps, dedupe day window, D-025 typing refactor, `make quality` gate, and the docs set. 18 tests passing.

## Current sprint (Sprint 2): Reliable ingestion

Goal: a feed failure, a bad response, or a duplicate never corrupts or stalls collection, and tests prove it. Plan, tasks, and order are in `docs/SPRINT_2.md`.

| #    | Item                                                            | Status  |
| ---- | --------------------------------------------------------------- | ------- |
| S2-1 | RSS client: configurable retries, 429/5xx retry, no truncation  | Done    |
| S2-2 | `fetch_feed` paths with mocked HTTP, malformed body is an error | Done    |
| S2-3 | Failure isolation: rollback on error, one bad feed is isolated  | Done    |
| S2-4 | In-batch and racing duplicates                                  | Done    |
| S2-5 | SQLite WAL and busy timeout                                     | Done    |
| S2-6 | Explicit CORS origins                                           | Done    |
| S2-7 | Verified NSE feed URLs (needs owner)                            | Blocked |

Push gate before the branch is pushed: `make check`, env-file check, compose smoke test (needs Docker on the laptop), Dockerfile hardening, minimal CI. Done on laptop: `make check` and the compose smoke test. First CI run still to confirm after push.

Out of scope (next): AI worker claim atomicity and stale-job recovery (D-030).

## Backlog by PRD slice

These follow `PRD.md` §15. Status shown is for the code as it exists today.

**Slice 1: Foundation.** Mostly done. Models, config, health endpoint, and tooling are in place. Open: `.env.example` vs `.env` drift (`API_BASE_URL` is in `.env` only).

**Slice 2: RSS collection.** Partial. Client, parser, normalizer, dedupe, persistence, and scheduler exist. Open: items 3–6 above, SSRF guard (needs `POST /feeds`), real feed URLs.

**Slice 3: Company intelligence.** Partial. Matching and linking run from `process_article`. Open: seed list has about 20 companies; fuzzy matching is not implemented (TODO); the `company_service.identify` confidence scoring is unverified against FR-04.

**Slice 4: AI intelligence.** Partial. Ollama client, prompts, schemas, and the worker exist. Open:

- Claim atomicity on SQLite (`with_for_update` is ignored).
- Stale `processing` rows are never recovered (PRD §8).
- Retry and availability handling are unverified.
- Sentiment is rule-based only; no Ollama fallback path is confirmed.

**Slice 5: Dashboard.** Not started. `app/dashboard/pages/` is empty. Pages 1–6 from PRD FR-10 are unbuilt. Open: date-range filters and export (TODO).

**Slice 6: Insights.** Partial. Overview, trending, sector, and briefing functions exist in `insight_service.py`. Open:

- `B023` loop-closure bug in `trending_companies` (wrong trend counts).
- Daily briefing has no end-to-end test.
- Sector aggregation is unverified against FR-08/FR-09.

**Slice 7: Deployment.** Partial. Dockerfile and `compose.yaml` exist but have not been run. Open:

- Dockerfile installs unpinned packages instead of using `uv.lock`.
- Container runs as root, with no `HEALTHCHECK` in the Dockerfile.
- SQLite WAL mode for multi-process writes (TODO).

## Known risks to resolve before a public push

- Real NSE feed URLs and terms of use are unverified (`feed_registry.py`).
- CORS allows all origins (`app/main.py`).
- No SSRF guard on feed URLs.
- `.env` contains real values locally. It is gitignored but must never be committed.

## Later (from PRD §17, out of MVP)

- SEBI and BSE announcement sources.
- Company investor-relations RSS feeds.
- Google News RSS as a discovery source, subject to its terms.
- ICICI Breeze stock price integration.
- Personalized watchlists and notifications.
- Advanced RAG over historical announcements.
