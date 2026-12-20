# TODO

## Next actions (in order)

- [ ] Owner: check NSE terms, then replace placeholder feed URLs in `app/collectors/feed_registry.py` (S2-7).
- [ ] Owner: decide commit message and push for Sprint 2 (branch `feature/sprint-2-ingestion-reliability`, from `main`). Not pushed yet.
- [ ] After push: confirm the first CI run is green (`.github/workflows/ci.yml`, runs `make check`).
- [ ] README pass (Sprint 2 DoD): `make check`, `API_HOST_PORT`, `DASHBOARD_HOST_PORT`, CORS setting, WAL.
- [ ] Sprint 3 start: AI worker claim atomicity on SQLite + stale `processing` recovery (PRD §8, D-030).

## Known gaps (later)

- [ ] insight_service.py: `trending_companies` closure captures loop variable (B023). Fix with test, then drop the per-file ignore in `pyproject.toml`.
- [ ] insight_service.py: per-company queries in `trending_companies` (N+1). Group in SQL.
- [ ] Decide on unique `link` and a migration tool (Alembic) before any schema change (D-026).
- [ ] Honor `Retry-After` on 429. Use `rss_max_concurrency` or remove the setting.
- [ ] Dashboard: date range filters and export.
- [ ] Expand company seed list (~20 names) and improve entity matching.
- [ ] Security scans in CI (dependency audit, image scan). See `docs/DEVSECOPS.md`.
