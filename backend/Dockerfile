FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

WORKDIR /app/backend

COPY backend/pyproject.toml /app/backend/pyproject.toml
RUN uv sync --no-dev

COPY backend /app/backend
COPY shared /app/shared

ENV PATH="/app/backend/.venv/bin:${PATH}"
ENV PYTHONPATH="/app/backend/src"

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
