# DevSecOps

State of Sprint 2 push gate. Source of truth for what is enforced, what is an exception, and what is missing.

## Enforced

| Area             | Control                                                                                                                                    | Where                                                                   |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| Quality gate     | `make check`: all pre-commit hooks (ruff, mypy, prettier, gitleaks, codespell, uv lock), then pytest with 80% coverage gate (D-037, D-038) | `Makefile`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`       |
| Secret scan      | gitleaks in pre-commit and a CI `secrets` job; narrow allowlist for the Sonar report target (D-039)                                        | `.pre-commit-config.yaml`, `.gitleaks.toml`, `.github/workflows/ci.yml` |
| Dependency audit | `make audit` (pip-audit on locked runtime deps) in CI, one dated ignore (D-035)                                                            | `Makefile`, `.github/workflows/ci.yml`                                  |
| Collection       | All default feeds ship disabled until NSE permission is confirmed (D-036)                                                                  | `app/collectors/feed_registry.py`                                       |
| CI               | Runs `make check` on push to main and develop, and on pull requests                                                                        | `.github/workflows/ci.yml`                                              |
| Secrets          | `.env` untracked; only `.env.example` tracked                                                                                              | `.gitignore`, check with `git ls-files \| grep '\.env'`                 |
| Containers       | uv pinned; locked install; non-root uid 1000                                                                                               | `Dockerfile` (D-033)                                                    |
| Network exposure | Ports on 127.0.0.1; CORS limited to configured origins                                                                                     | `compose.yaml`, `app/main.py` (D-029, D-034)                            |
| Input            | Feed size limit; malformed feed is an error                                                                                                | `app/collectors/rss_client.py`, `app/services/news_service.py`          |

## Exceptions

- No `HEALTHCHECK` in the image. Compose checks the API (D-032).
- pip-audit ignores `CVE-2026-137940` (Pillow 13.0.0, via streamlit). No fixed version found. No app code imports PIL (checked 2026-12-25). Re-check by 2027-01-01 (D-035).
- `B023` per-file ignore stays in `pyproject.toml` until the insight fix lands.

## Not yet in place

- Trivy and SonarQube run locally (`make scan-image`, `make sonar`), not in CI, because their servers run on the laptop. Actions are pinned to tags, not SHAs, until SHAs can be verified.
- No SSRF guard on feed URLs. Needed once `POST /feeds` exists (D-023).
- Trivy config scan is report-only and covers the Dockerfile only. `compose.yaml` is not scanned and is reviewed by hand (D-040).
- Docker build and compose smoke test ran on the owner's laptop only, not in CI.
- First CI run not yet observed (not pushed).
- Ollama path (ai-worker) not verified in Docker.
