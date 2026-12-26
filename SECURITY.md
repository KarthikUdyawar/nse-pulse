# Security

## Reporting a problem

Report security problems to the repository owner directly. Do not open a public issue for a vulnerability.

## Supported versions

Version 0.1.0 (MVP). Sprint 2 work is on branch `feature/sprint-2-ingestion-reliability` until it is merged.

## Controls in place

- **Secrets:** `.env` is untracked. `.env.example` holds no real values. gitleaks runs in pre-commit and in CI (D-039).
- **Network:** Docker ports bind to `127.0.0.1` (D-034). CORS is limited to `CORS_ORIGINS` (S2-6).
- **Containers:** pinned uv, non-root user uid 1000 (D-033). No `HEALTHCHECK` in the image. Compose checks the API (D-032).
- **Dependencies:** `make audit` runs pip-audit. One dated ignore, for CVE-2026-137940 (D-035).
- **Input:** RSS bodies are capped at 10 MB. Malformed feeds are recorded as errors (S2-1, S2-2).
- **Collection:** all feeds ship disabled until NSE's written permission is confirmed (D-036).

## Known gaps

- **No authentication.** The API has no auth. Keep it on localhost.
- **Local dev binds to all interfaces.** `make api` and `make dashboard` bind to `0.0.0.0`. Use Docker for localhost-only access.
- **No SSRF guard on feed URLs.** `POST /feeds` already exists, so any URL can be registered through the API. Add a guard before exposing the API beyond the owner (D-023).
- **Trivy does not scan `compose.yaml`** (D-040). It is reviewed by hand.
- **Claim atomicity and stale jobs** (D-010): AI worker claims are not atomic on SQLite.
- **Not verified:** the first CI run, and the gitleaks job on CI.
