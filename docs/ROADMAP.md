# NSE Pulse: Roadmap

Status is based on the code at commit `11d3aeb`. "Partial" means the code exists but has known gaps listed in `docs/ARCHITECTURE.md`. Dates are not set; sprints are ordered, not timed.

## Current sprint: Collector path correct and tested

Goal: fetch, parse, dedupe, and store RSS announcements correctly, with tests. Repo clean enough to push.

| #   | Item                                               | Status           |
| --- | -------------------------------------------------- | ---------------- |
| 1   | Lint and config cleanup                            | Done (`4bb0de7`) |
| 2   | Parser timestamp (mypy fix, timestamp tests)       | Done (`cdd50b5`) |
| 3   | Dedupe title-fallback boundary (test first)        | Next             |
| 4   | `fetch_feed` tests with mocked HTTP                | Pending          |
| 5   | Feed-failure isolation test                        | Pending          |
| 6   | Bounded response size (stream, not full read)      | Pending          |
| 7   | Mypy green for `app/services` and `app/collectors` | Partial          |
| 8   | Repo hygiene                                       | Mostly done      |

Docs (`CLAUDE.md`, `docs/ARCHITECTURE.md`) are done as the sprint's first deliverable.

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
