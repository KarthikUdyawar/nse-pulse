# DevSecOps

State of Sprint 2 push gate. Source of truth for what is enforced, what is an exception, and what is missing.

## Enforced

| Area             | Control                                                             | Where                                                          |
| ---------------- | ------------------------------------------------------------------- | -------------------------------------------------------------- |
| Quality gate     | `make check`: lint, format, mypy strict, markdown, tests            | `Makefile`, `.github/workflows/ci.yml`                         |
| CI               | Runs `make check` on push to main and develop, and on pull requests | `.github/workflows/ci.yml`                                     |
| Secrets          | `.env` untracked; only `.env.example` tracked                       | `.gitignore`, check with `git ls-files \| grep '\.env'`        |
| Containers       | uv pinned; locked install; non-root uid 1000                        | `Dockerfile` (D-033)                                           |
| Network exposure | Ports on 127.0.0.1; CORS limited to configured origins              | `compose.yaml`, `app/main.py` (D-029, D-034)                   |
| Input            | Feed size limit; malformed feed is an error                         | `app/collectors/rss_client.py`, `app/services/news_service.py` |

## Exceptions

- No `HEALTHCHECK` in the image. Compose checks the API (D-032).
- `B023` per-file ignore stays in `pyproject.toml` until the insight fix lands.

## Not yet in place

- No dependency audit (`pip-audit`) or image scan (Trivy) in CI.
- No SSRF guard on feed URLs. Needed once `POST /feeds` exists (D-023).
- Docker build and compose smoke test ran on the owner's laptop only, not in CI.
- First CI run not yet observed (not pushed).
- Ollama path (ai-worker) not verified in Docker.
