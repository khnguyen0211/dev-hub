# dev-hub server image: FastAPI app (REST + MCP), migrations run at start. Pinned base, non-root, health check.
# Build: docker compose build server (context: server/).
FROM python:3.13-slim AS build
# uv only builds the virtualenv from the lock file; it is not in the runtime image.
COPY --from=ghcr.io/astral-sh/uv:0.11.7 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app
RUN uv sync --frozen --no-dev

FROM python:3.13-slim
RUN useradd --system --uid 10001 --no-create-home devhub && mkdir /data && chown devhub /data
WORKDIR /app
COPY --from=build /app /app
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 DEVHUB_DATA_DIR=/data
# Which code runs (plan 005 FR-16): metadata layers after every COPY, so a new commit rebuilds no content layer.
ARG DEVHUB_COMMIT=
ENV DEVHUB_COMMIT=$DEVHUB_COMMIT
LABEL org.opencontainers.image.revision=$DEVHUB_COMMIT
USER devhub
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=120s --retries=5 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2)"]
# The start period leaves time for a long migration (plan 009 D8).
# Migrations first; a failed migration stops the container instead of serving an old schema.
# Only the proxy reaches this port (internal network), so its forwarded headers are trusted.
CMD ["sh", "-c", "mkdir -p /data/tmp && alembic upgrade head && exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*' --no-server-header"]
