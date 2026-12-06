.PHONY: install seed start api worker-rss worker-ai dashboard test lint typecheck docker-up docker-down

install:
	uv sync
	uv sync --extra dev

seed:
	uv run python scripts/seed_companies.py

api:
	uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

worker-rss:
	uv run python -m app.workers.rss_worker

worker-ai:
	uv run python -m app.workers.ai_worker

dashboard:
	uv run streamlit run app/dashboard/app.py --server.port 8501 --server.address 0.0.0.0

start: seed
	@echo "Start services in separate terminals:"
	@echo "  make api"
	@echo "  make worker-rss"
	@echo "  make worker-ai"
	@echo "  make dashboard"
	@echo ""
	@echo "Or use: make docker-up"

test:
	uv run pytest -q

lint:
	uv run ruff check app tests scripts

typecheck:
	uv run mypy app

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down
