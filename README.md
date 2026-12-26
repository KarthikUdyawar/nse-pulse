# NSE Pulse

**Local-first Market News Intelligence Platform** for NSE announcements.

Version: 0.1.0 (MVP)

## Features

- RSS collection from NSE feeds every 15 minutes (all default feeds ship disabled, see below)
- SQLite persistence in WAL mode, with duplicate detection
- Company and symbol identification
- Rule-based classification and sentiment, plus optional local AI summaries (Ollama)
- Streamlit dashboard
- FastAPI backend with OpenAPI docs

## Before you collect news

All default feeds ship **disabled** (D-036). NSE's Terms of Use bar automated data collection and storing content without NSE's written permission. Confirm that with NSE before you enable a feed. To enable one:

```bash
curl -X PATCH http://127.0.0.1:8000/feeds/<id> -H "Content-Type: application/json" -d '{"enabled": true}'
```

The default feed URLs are placeholders until they are verified (S2-7). `make seed` adds missing feeds only, so a database seeded before this change keeps its old `enabled` values.

## Quick start (local)

```bash
make install        # uv sync and dev extras
make hooks          # install pre-commit hooks
cp .env.example .env
make seed           # companies and default feeds

make api            # Terminal 1
make worker-rss     # Terminal 2
make worker-ai      # Terminal 3, optional, needs Ollama
make dashboard      # Terminal 4
```

- Dashboard: <http://localhost:8501>
- API: <http://localhost:8000>
- API docs: <http://localhost:8000/docs>

`make api` and `make dashboard` bind to `0.0.0.0`, so anything on your network can reach them. Use Docker for localhost-only access.

## Docker

```bash
mkdir -p data
docker compose up --build -d
```

- Host ports are bound to `127.0.0.1`. Set `API_HOST_PORT` (default 8000) and `DASHBOARD_HOST_PORT` (default 8501) to change them, e.g. `API_HOST_PORT=8010 docker compose up -d`.
- Containers reach Ollama on the host at `host.docker.internal`. Run `ollama serve` on the host for AI features. Collection continues if Ollama is down.
- `CORS_ORIGINS` sets the browser origins allowed to call the API. Default: `http://localhost:8501`.

## Database

SQLite, with WAL mode, a busy timeout and foreign keys on. All processes share `data/nse_pulse.db`. Schema changes need a migration tool; none exists yet (D-026).

## Quality gate

```bash
make check
```

Runs every pre-commit hook (ruff, mypy, prettier, gitleaks, codespell, pyproject-fmt, uv lock), then pytest with an 80% coverage gate. A hook that rewrites a file fails the run: review the change and run `make check` again. CI runs the same gate.

Other targets:

- `make audit`: dependency audit with `pip-audit`
- `make coverage`: coverage report, written to `backup/coverage.xml`
- `make scan-image`: Trivy scan of the built image (needs `../trivy-docker-scanner`)
- `make scan-config`: Trivy config scan of the Dockerfile. Report only. `compose.yaml` is not covered (D-040)
- `make sonar`: SonarQube scan against a local server

## Important notes

- Verify NSE's terms before enabling any feed (see above).
- This is a research tool, **not** a trading bot. No buy or sell recommendations are generated.

## Project structure

- `app/api/`: FastAPI routes
- `app/collectors/`: RSS client, parser, normalizer, feed registry
- `app/services/`: business logic
- `app/ai/`: Ollama client, prompts, output schemas
- `app/workers/`: background processes
- `app/dashboard/`: Streamlit UI
- `app/models/`: SQLAlchemy models
- `tests/`: unit and integration tests
- `scripts/`: seed script

See `docs/ARCHITECTURE.md` for data flow and known gaps.

## Docs

- `CLAUDE.md`: guidance for working in this repo
- `docs/SPRINT_2.md`, `docs/TODO.md`: current sprint
- `docs/DECISIONS.md`: decision log
- `docs/DEVSECOPS.md`: what is enforced, what is an exception
- `docs/ARCHITECTURE.md`: processes, data flow, known gaps
- `SECURITY.md`: how to report a problem, and known gaps
- `CHANGELOG.md`: notable changes
