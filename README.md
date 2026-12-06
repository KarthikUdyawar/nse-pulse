# NSE Pulse

**Local-first Market News Intelligence Platform** for NSE announcements.

Version: 0.1.0 (MVP)

## Features

- Scheduled RSS collection from NSE feeds (every 15 min)
- SQLite persistence with duplicate detection
- Company / symbol identification
- Rule-based + AI classification & sentiment
- Local Ollama summarization
- Streamlit dashboard (overview, explorer, company/sector views, monitoring)
- FastAPI backend with OpenAPI docs

## Quick Start (local)

```bash
# Install
uv sync
cp .env.example .env

# Seed companies + default feeds
make seed

# Terminal 1 – API
make api

# Terminal 2 – RSS worker
make worker-rss

# Terminal 3 – AI worker (optional, needs Ollama)
make worker-ai

# Terminal 4 – Dashboard
make dashboard
```

- Dashboard: http://localhost:8501
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Docker

```bash
mkdir -p data
docker compose up --build -d
```

Ensure Ollama is running on the host (`ollama serve`) if you want AI features.
The app continues collecting news even if Ollama is unavailable.

## Important Notes

- Verify NSE RSS terms of use before enabling automated collection.
- Default feed URLs in `app/collectors/feed_registry.py` are examples — replace with currently permitted official endpoints.
- This is a research tool, **not** a trading bot. No buy/sell recommendations are generated.

## Project Structure

See PRD for full architecture. Key packages under `app/`:

- `api/` – FastAPI routes
- `collectors/` – RSS client, parser, scheduler
- `services/` – business logic
- `ai/` – Ollama client
- `workers/` – background processes
- `dashboard/` – Streamlit UI
- `models/` – SQLAlchemy models

## Tests

```bash
make test
```
