# Stack — amail-md

## Language and runtime

- **Python 3.13** (see `pyproject.toml` `requires-python` and mypy/ruff config).
- Package built with `uv_build` backend.

## Package manager / tooling

- **uv** for environment, dependency resolution and command execution (`uv run`).
- Lockfile: `uv.lock` (tracked).

## Runtime dependencies

- `markdown-it-py` + `mdit-py-plugins` — Markdown parsing and attrs extension.
- `mrml` — MJML-to-HTML compilation (Rust binding; no Node.js runtime).

## Optional dependencies

- `typer>=0.9.0` — declared as `cli` extra (CLI currently uses `argparse`; migration is a backlog story).

## Dev / quality tooling

- `pytest` — tests (`tests/`, configured in `pyproject.toml`).
- `ruff` — lint + format (rules include E,W,F,I,UP,B,C4,SIM,N,RET,RUF,ANN,D).
- `mypy` — static typing (`disallow_untyped_defs` etc., strict-ish).
- `zensical` + `mkdocstrings-python` (docs group) — documentation build.

## Harness / workflow

- Two-stage harness (`scripts/harness.py`, pure logic in `scripts/harness_lib.py`).
- Stages: PLANNING (foundation only) -> DEVELOPMENT (stories/activities).
- State tracked in `.harness/state.json` (tracked); session plan in
  `activities.json` (local). User stories in `BACKLOG.md`.

## Key decisions (see ADRs)

- Use MRML (Rust) instead of Node MJML toolchain.
- Use markdown-it-py with attrs plugin for parsing.
- Registry-based segmenter/MJML rendering per element type.
- Two-stage harness with story-scoped TDD and user approval.
