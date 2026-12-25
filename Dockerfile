FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim
WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY app ./app
ENV PORT=8000 DATA_DIR=/data
# One process only: the page you're on lives in its memory.
CMD ["sh", "-c", "exec .venv/bin/uvicorn --factory app.main:create_app --host 0.0.0.0 --port $PORT --no-access-log"]
