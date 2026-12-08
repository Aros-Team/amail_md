# syntax=docker/dockerfile:1

# Toolchain for the native parser. `amail-md-comrak` is a Rust/PyO3 extension
# built from `crates/comrak_parser`, so the build stage needs a modern Rust
# compiler (edition 2024, MSRV 1.85) next to the Python toolchain.
FROM rust:1.99-slim-bookworm AS rust

# Builder: resolve the locked runtime dependencies and install the project with
# only the playrun extra into an isolated virtualenv. No dev dependencies.
FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim AS builder

# The runtime sets PYTHONDONTWRITEBYTECODE=1, so the bytecode that uv would
# compile during install is never used. Skipping it here keeps the virtualenv
# small without changing how modules are imported.
ENV UV_COMPILE_BYTECODE=0 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

# The Rust toolchain is copied from the official image. The C linker comes from
# Debian because linking the cdylib needs a system `cc`.
COPY --from=rust /usr/local/rustup /usr/local/rustup
COPY --from=rust /usr/local/cargo /usr/local/cargo
ENV RUSTUP_HOME=/usr/local/rustup \
    CARGO_HOME=/usr/local/cargo \
    PATH="/usr/local/cargo/bin:${PATH}"

RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libc6-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Only the inputs required to build and install the project. `crates/` holds
# the `amail-md-comrak` path dependency declared by pyproject.toml.
COPY pyproject.toml uv.lock README.md LICENSE ./
COPY src ./src
COPY crates ./crates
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

# Safe slim pass: drop artifacts that are never imported at runtime instead of
# moving to a minimal/distroless base image.
#
# - ``__pycache__`` directories and ``*.pyc`` files are bytecode caches. The
#   runtime sets ``PYTHONDONTWRITEBYTECODE=1`` and Python recompiles from source
#   on demand, so removing them changes no behavior.
# - ``tests``/``test`` directories bundled inside site-packages are development
#   fixtures of the dependencies, not part of their import surface.
#
# ``*.dist-info`` metadata, the dependency packages themselves and every
# ``__init__.py`` stay in place, so imports, version lookups and FastAPI's
# dependency resolution keep working.
RUN find /app/.venv /app/src /app/playrun -type d -name __pycache__ -prune -exec rm -rf {} + \
    && find /app/.venv /app/src /app/playrun -type f -name '*.pyc' -delete \
    && find /app/.venv -type d \( -name tests -o -name test \) -prune -exec rm -rf {} +

USER playrun

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/health').status == 200 else 1)"]

CMD ["uvicorn", "playrun.app:app", "--host", "0.0.0.0", "--port", "8080"]
