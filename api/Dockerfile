# Build from the repository root: the image needs the law text in data/processed.
FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv
WORKDIR /app/api
COPY api/pyproject.toml api/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY data/processed ../data/processed
COPY api/src src
COPY api/db db
RUN uv sync --locked --no-dev
USER nobody
ENV PATH="/app/api/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1
CMD ["uvicorn", "labour_law.main:app", "--host", "0.0.0.0", "--port", "8000"]
