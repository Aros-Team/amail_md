# Stack — amail-md

## Language and runtime

- **Python 3.13** (see `pyproject.toml` `requires-python` and ruff/ty config).
- Package built with `uv_build` backend.

## Package manager / tooling

- **uv** for environment, dependency resolution and command execution (`uv run`).
- Lockfile: `uv.lock` (tracked).

## Runtime dependencies

- `amail-md-comrak` — the comrak Markdown parser exposed to Python as
  `amail_md_comrak` through a PyO3 extension (ADR-011). It is the only parser
  and a mandatory dependency (ADR-015).
- `mrml` — MJML-to-HTML compilation (Rust binding; no Node.js runtime).

## comrak parser (only parser)

- `crates/comrak_parser` — `comrak` 1.3 (CommonMark + GFM) exposed to Python as
  `amail_md_comrak` through a PyO3 extension, built with `maturin` (ADR-011).
- Declared as the regular dependency `amail-md-comrak` in `pyproject.toml`,
  resolved from `crates/comrak_parser` via `[tool.uv.sources]`, so `uv sync`
  builds and installs the compiled extension in the project venv.
- There is no Python parser fallback and `AMAIL_PARSER` is no longer read:
  `get_parser()` always returns `ComrakParser` and raises
  `ParserUnavailableError` when the extension cannot be imported (ADR-015).
- Parsing only: the segmenter and linter stay in Python.
- Platforms without a prebuilt wheel build the crate from source with Rust and
  `maturin`.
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

Ver `docs/adrs/index.md` para el historial de ADRs de la librería (001-015).
Las decisiones de arquitectura relevantes incluyen: uso de MRML (Rust) en lugar
de toolchain Node de MJML, parser comrak + PyO3 como único parser (ADR-015), y
pipeline por registros (segmenter/MJML).
