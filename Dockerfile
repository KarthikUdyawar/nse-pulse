FROM python:3.12-slim

# Pinned uv, matching local development.
COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /uvx /bin/

RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    PATH="/app/.venv/bin:$PATH" \
    PYTHONPATH=/app \
    PYTHONUNBUFFERED=1 \
    DATABASE_URL=sqlite:////app/data/nse_pulse.db

WORKDIR /app

# Dependencies first, so code changes do not reinstall them. Locked versions only.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project

COPY app ./app
COPY scripts ./scripts
RUN uv sync --frozen --no-dev

# Run as a non-root user. The data directory is the only writable path.
RUN useradd --create-home --uid 1000 app \
    && mkdir -p /app/data \
    && chown -R app:app /app/data
USER app

# No HEALTHCHECK here: compose defines the API check. A check in the image would mark
# the workers and dashboard unhealthy, since they do not serve port 8000.
EXPOSE 8000 8501
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
