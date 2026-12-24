# dev-hub server image: FastAPI app (REST + MCP), migrations run at start. Pinned base, non-root, health check.
# Build: docker compose build server (context: server/).
# Layers by how often they change (ADR 0034): the libraries (160 MB) are one layer that only a changed dependency makes
# again; the code (1 MB) comes after it. A change of one line, or of our version number, stores no second copy of them.
FROM python:3.13-slim AS manifest
# Our own version number changes with every release and no library depends on it: without it the files below, and so the
# libraries layer, stay the same (a COPY compares contents, not times).
WORKDIR /manifest
COPY pyproject.toml uv.lock ./
RUN sed -i '/^name = "devhub-server"$/{n;s/^version = .*/version = "0"/}' pyproject.toml uv.lock

FROM python:3.13-slim AS build
# uv only builds the virtualenv from the lock file; it is not in the runtime image.
COPY --from=ghcr.io/astral-sh/uv:0.11.7 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY --from=manifest /manifest/ ./
RUN uv sync --frozen --no-dev --no-install-project

FROM python:3.13-slim
RUN useradd --system --uid 10001 --no-create-home devhub && mkdir /data && chown devhub /data
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app
# PYTHONPATH: the project itself is not installed in the virtualenv, and the alembic command does not look in the
# working directory; without it the migrations cannot import `app` and the server does not start.
ENV PATH=/app/.venv/bin:$PATH PYTHONPATH=/app PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 DEVHUB_DATA_DIR=/data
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
