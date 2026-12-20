# TODO

## Status: Sprint 2 (reliable ingestion), not merged, not pushed

Branch `feature/sprint-2-ingestion-reliability`, head `df8030b`. Do not merge to `main` until S2-7 and the README pass are done.

| Item                                                   | Status                                                                       |
| ------------------------------------------------------ | ---------------------------------------------------------------------------- |
| S2-1 RSS client retries, size limit                    | Done                                                                         |
| S2-2 `fetch_feed` tests, malformed body is an error    | Done                                                                         |
| S2-3 Rollback, failure isolation                       | Done                                                                         |
| S2-4 In-batch and racing duplicates                    | Done                                                                         |
| S2-5 SQLite WAL and busy timeout                       | Done                                                                         |
| S2-6 Explicit CORS, safe local exposure                | Done                                                                         |
| Push gate: Dockerfile, `make check`, CI, compose ports | Done in code. Docker smoke test passed on laptop. First CI run pending push. |
| S2-7 Verified NSE feed URLs                            | Blocked on owner (check NSE terms)                                           |
| README pass (Sprint 2 DoD)                             | Not started                                                                  |

Verified: 47 tests pass, `make check` green (laptop and clone), `docker compose up` healthy on laptop (`API_HOST_PORT=8010`).

## Next actions (in order)

- [ ] Owner: check NSE terms. Replace placeholder feed URLs in `app/collectors/feed_registry.py` (S2-7).
- [ ] README pass: `make check`, `API_HOST_PORT`, `DASHBOARD_HOST_PORT`, CORS setting, WAL.
- [ ] Owner: squash or keep commits, then push. Confirm the first CI run is green.
- [ ] Sprint 3: AI worker claim atomicity on SQLite and stale `processing` recovery (PRD §8, D-030).

## Known gaps (later)

- [ ] insight_service.py: `trending_companies` closure captures loop variable (B023). Fix with test, then drop the per-file ignore in `pyproject.toml`.
- [ ] insight_service.py: per-company queries in `trending_companies` (N+1). Group in SQL.
- [ ] Decide on unique `link` and a migration tool (Alembic) before any schema change (D-026).
- [ ] Honor `Retry-After` on 429. Use `rss_max_concurrency` or remove the setting.
- [ ] Dashboard: date range filters and export.
- [ ] Expand company seed list (~20 names) and improve entity matching.
- [ ] Security scans in CI (dependency audit, image scan). See `docs/DEVSECOPS.md`.
