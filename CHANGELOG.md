# Changelog

All notable changes. Format follows Keep a Changelog.

## [Unreleased]

### Added

- `make check` runs every pre-commit hook, then pytest with an 80% coverage gate (D-037, D-038).
- Pre-commit hooks: ruff, mypy, prettier, gitleaks, codespell, pyproject-fmt, uv lock.
- gitleaks secret scan with a narrow allowlist for the Sonar report target (D-039).
- Dependency audit (`make audit`) with a dated ignore for CVE-2026-137940 (D-035).
- Coverage reporting (`make coverage`) and local SonarQube targets (`make sonar`, `make sonar-report`).
- Trivy image scan (`make scan-image`) and Dockerfile config scan (`make scan-config`, D-040).
- Tests for feed registry, error handler, feeds and news routes, insight service, Ollama client, and worker loops.

### Changed

- RSS client: retries on retryable errors, retryable status policy, 10 MB size limit (S2-1).
- Failed feed writes roll back. One bad feed no longer stops the cycle (S2-3).
- In-batch and racing duplicates are handled (S2-4).
- SQLite runs in WAL mode with a busy timeout (S2-5).
- CORS origins are explicit, set by `CORS_ORIGINS` (S2-6).
- Docker: pinned uv, non-root user (uid 1000), host ports bound to `127.0.0.1` (D-033, D-034).
- All default feeds ship disabled (D-036).

### Fixed

- A malformed 200 feed body is an error, not a silent success (S2-2).

### Known issues

- Feed URLs are placeholders until verified and permitted (S2-7).
- AI claim atomicity is not met on SQLite (D-010). Stale `processing` articles are not recovered.
- `compose.yaml` is not scanned by Trivy (D-040).
