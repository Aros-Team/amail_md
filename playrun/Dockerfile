# syntax=docker/dockerfile:1

# Builder: resolve the locked runtime dependencies and install the project with
# only the playrun extra into an isolated virtualenv. No dev dependencies.
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

# Only the packaging inputs required to build and install the project.
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
COPY playrun ./playrun

RUN uv sync --frozen --no-dev --no-editable --extra playrun

# Runtime: a slim Python base with no compiler or build tooling. Only the
# virtualenv, the library sources and the playground app are copied in.
FROM python:3.13-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

RUN useradd --create-home --uid 10001 playrun

COPY --from=builder --chown=playrun:playrun /app/.venv /app/.venv
COPY --from=builder --chown=playrun:playrun /app/src /app/src
COPY --from=builder --chown=playrun:playrun /app/playrun /app/playrun

USER playrun

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/health').status == 200 else 1)"]

CMD ["uvicorn", "playrun.app:app", "--host", "0.0.0.0", "--port", "8080"]
