# CLAUDE.md

Guidance for working in this repo. Keep it short and accurate.

## Commands

```bash
make install        # uv sync + dev extras
make hooks          # install pre-commit hooks
make seed           # seed companies and default feeds (feeds ship disabled)
make api            # FastAPI on :8000 (binds 0.0.0.0)
make worker-rss     # RSS collector
make worker-ai      # AI worker (needs Ollama)
make dashboard      # Streamlit on :8501 (binds 0.0.0.0)
make test           # pytest
make check          # full gate: all pre-commit hooks, then pytest with 80% coverage (CI runs this)
make lint           # ruff check --fix app tests scripts
make typecheck      # mypy app
make audit          # pip-audit on locked runtime deps
make coverage       # coverage report, writes backup/coverage.xml
```

## Layout

- `app/api/`: FastAPI routes. Keep business logic out of routes.
- `app/collectors/`: RSS fetch, parse, normalize, feed registry.
- `app/services/`: business logic (news, insights, classification, sentiment, companies).
- `app/ai/`: Ollama client, prompts, output schemas.
- `app/workers/`: long-running processes.
- `app/models/`: SQLAlchemy models. `app/schemas/`: Pydantic API schemas.
- `docs/`: PRD, TODO, ROADMAP, SPRINT_2, DECISIONS, DEVSECOPS, UI_UX_DESIGN, USER_FLOW. Architecture is in `docs/ARCHITECTURE.md`.

## Rules

- Timestamps are UTC. Use `datetime.now(UTC)`.
- Type hints everywhere.
- SQLite foreign keys ON (set in `app/core/database.py`).
- Validate all AI output with Pydantic.
- No buy/sell recommendations in any output.
- No external paid AI APIs.
- Never commit `.env`, `data/*.db`, or `backup/`.
- Tests never call live NSE feeds. Use `tests/fixtures/`.
- Feeds ship disabled. Do not enable a feed until NSE's written permission is confirmed (D-036).
- Test first for behaviour changes.

## Status

Tests: 84 passing. Coverage: 91.5%, gate at 80%, target 90% reached. Lint: clean, with a per-file ignore for `B023` until its fix lands (see `docs/ARCHITECTURE.md`, Known gaps). Current sprint: `docs/SPRINT_2.md`, `docs/TODO.md`.
