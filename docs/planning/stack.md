# Stack — amail-md

## Language and runtime

- **Python 3.13** (see `pyproject.toml` `requires-python` and ruff/ty config).
- Package built with `uv_build` backend.

## Package manager / tooling

- **uv** for environment, dependency resolution and command execution (`uv run`).
- Lockfile: `uv.lock` (tracked).

## Runtime dependencies

- `markdown-it-py` + `mdit-py-plugins` — Markdown parsing and attrs extension
  (fallback parser when the compiled wheel is unavailable).
- `mrml` — MJML-to-HTML compilation (Rust binding; no Node.js runtime).

## comrak parser (default)

- `crates/comrak_parser` — `comrak` 1.3 (CommonMark + GFM) exposed to Python as
  `amail_md_comrak` through a PyO3 extension, built with `maturin` (ADR-011).
- Declared as the regular dependency `amail-md-comrak` in `pyproject.toml`,
  resolved from `crates/comrak_parser` via `[tool.uv.sources]`, so `uv sync`
  builds and installs the compiled extension in the project venv.
- `markdown-it-py` remains a runtime dependency only as the fallback parser.
- Parsing only: the segmenter and linter stay in Python.
- Selected at runtime by `AMAIL_PARSER` (`auto` / `comrak` / `markdown-it`);
  `auto` uses the comrak extension when it imports and falls back to
  `markdown-it-py` only when the wheel is unavailable.
- Wheels are built by `.github/workflows/comrak-parser.yml` for Linux, macOS and
  Windows on Python 3.13.

## Optional dependencies

- `typer>=0.9.0` — declared as `cli` extra (CLI currently uses `argparse`; migration is a backlog story).

## Dev / quality tooling

- `pytest` — tests (`tests/`, configured in `pyproject.toml`).
- `ruff` — lint + format (rules include E,W,F,I,UP,B,C4,SIM,N,RET,RUF,ANN,D).
- `ty` — static type checking (Astral/uv toolchain).
- `zensical` + `mkdocstrings-python` (docs group) — documentation build.

## Harness / workflow

- Two-stage harness (`scripts/harness.py`, pure logic in `scripts/harness_lib.py`).
- Stages: PLANNING (foundation only) -> DEVELOPMENT (stories/activities).
- State tracked in `.harness/state.json` (tracked); session plan in
  `activities.json` (local). User stories in `BACKLOG.md`.

## Decisiones clave

Ver `docs/adrs/index.md` para el historial de ADRs de la librería (001-011).
Las decisiones de arquitectura relevantes incluyen: uso de MRML (Rust) en lugar
de toolchain Node de MJML, parser comrak + PyO3 como opción por defecto
con fallback a markdown-it-py, y pipeline por registros (segmenter/MJML).
