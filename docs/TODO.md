# TODO

## Status: Sprint 2 (reliable ingestion), not merged, not pushed

Branch `feature/sprint-2-ingestion-reliability`, head `6243d34`. Do not merge to `main` until S2-7 is done. README pass is done in the sandbox. Merge decision is open (see Next actions).

| Item                                                   | Status                                                                                                                                     |
| ------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------ |
| S2-1 RSS client retries, size limit                    | Done                                                                                                                                       |
| S2-2 `fetch_feed` tests, malformed body is an error    | Done                                                                                                                                       |
| S2-3 Rollback, failure isolation                       | Done                                                                                                                                       |
| S2-4 In-batch and racing duplicates                    | Done                                                                                                                                       |
| S2-5 SQLite WAL and busy timeout                       | Done                                                                                                                                       |
| S2-6 Explicit CORS, safe local exposure                | Done                                                                                                                                       |
| Push gate: Dockerfile, `make check`, CI, compose ports | Done in code. Docker smoke test passed on laptop. `make check` now runs pre-commit and pytest, green on laptop. First CI run pending push. |
| S2-7 Verified NSE feed URLs                            | Blocked: NSE written permission needed (D-036). Placeholder feeds ship disabled.                                                           |
| README pass (Sprint 2 DoD)                             | Done in sandbox: README, CLAUDE, ARCHITECTURE, CHANGELOG, SECURITY. Not yet applied on laptop.                                             |
| Coverage gate 80%, target 90%                          | Done: 91.5% measured on laptop. Gate stays at 80 (D-038).                                                                                  |
| Feeds ship disabled (D-036)                            | Done in code, pending PR. Enable a feed only after NSE permission.                                                                         |
| pre-commit hooks, gitleaks allowlist (D-037, D-039)    | Done on laptop. All hooks pass.                                                                                                            |
| Trivy config scan, report only (D-040)                 | Done: Dockerfile clean at HIGH/CRITICAL. Compose not covered by Trivy.                                                                     |

Verified on laptop: 84 tests pass, `make check` green (pre-commit and pytest). Docker: `docker compose up` healthy on laptop (`API_HOST_PORT=8010`).

## Next actions (in order)

- [ ] Owner: check NSE terms. Replace placeholder feed URLs in `app/collectors/feed_registry.py` (S2-7).
- [x] README pass done in sandbox (see above). Apply on laptop.
- [ ] Decide: merge with S2-7 open (feeds disabled, D-036), or wait for NSE. The rule above says wait.
- [ ] Owner: squash or keep commits, then push. Confirm the first CI run is green.
- [ ] Sprint 3: AI worker claim atomicity on SQLite and stale `processing` recovery (PRD §8, D-030).

## Known gaps (later)

- [ ] insight_service.py: `trending_companies` closure captures loop variable (B023). Fix with test, then drop the per-file ignore in `pyproject.toml`.
- [ ] insight_service.py: per-company queries in `trending_companies` (N+1). Group in SQL.
- [ ] Decide on unique `link` and a migration tool (Alembic) before any schema change (D-026).
- [ ] Honor `Retry-After` on 429. Use `rss_max_concurrency` or remove the setting.
- [ ] Dashboard: date range filters and export.
- [ ] Expand company seed list (~20 names) and improve entity matching.
- [ ] Image scan (Trivy) in CI. Dependency audit is already in CI (`make audit`). See `docs/DEVSECOPS.md`.
