# CLAUDE.md

Guidance for working in this repo. Keep it short and accurate.

## Commands

```bash
make install        # uv sync + dev extras
make seed           # seed companies and default feeds
make api            # FastAPI on :8000
make worker-rss     # RSS collector
make worker-ai      # AI worker (needs Ollama)
make dashboard      # Streamlit on :8501
make test           # pytest
make lint           # ruff check app tests scripts
make check          # verify only: lint, format, mypy, markdown, tests (CI runs this)
make typecheck      # mypy app
```

## Layout

- `app/api/`: FastAPI routes. Keep business logic out of routes.
- `app/collectors/`: RSS fetch, parse, normalize.
- `app/services/`: business logic (news, insights, classification, sentiment, companies).
- `app/ai/`: Ollama client, prompts, output schemas.
- `app/workers/`: long-running processes.
- `app/models/`: SQLAlchemy models. `app/schemas/`: Pydantic API schemas.
- `docs/`: PRD, TODO, ROADMAP, SPRINT_2, DECISIONS, UI_UX_DESIGN, USER_FLOW. Architecture is in `docs/ARCHITECTURE.md`.

## Rules

- Timestamps are UTC. Use `datetime.now(UTC)`.
- Type hints everywhere.
- SQLite foreign keys ON (set in `app/core/database.py`).
- Validate all AI output with Pydantic.
- No buy/sell recommendations in any output.
- No external paid AI APIs.
- Never commit `.env`, `data/*.db`, or `backup/`.
- Tests never call live NSE feeds. Use `tests/fixtures/`.

## Status

Tests: 47 passing. Lint: clean, with a per-file ignore for `B023` until its fix lands (see `docs/ARCHITECTURE.md`, Known gaps). Current sprint plan: `docs/SPRINT_2.md`.
