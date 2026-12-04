# Verification — amail-md

> Two-stage harness. Engine: `scripts/harness.py` (Python). Pure logic: `scripts/harness_lib.py`.
> State: `.harness/state.json` (tracked). Plan: `activities.json` (local). Stories: `BACKLOG.md`.

## Stages

| Stage | Purpose | Allowed work |
|---|---|---|
| `planning` | Foundation (docs/planning, backlog, harness contract) | docs/planning/**, BACKLOG.md, AGENTS.md, .opencode/**, scripts/**, progress/**, tooling manifests |
| `development` | Build stories via activities | code, tests, docs, as scoped by activity touches |

Transition is one-way: `--start-dev --user-approved --by <name>` (only after planning is green).

## Commands

| Command | When | What it checks |
|---|---|---|
| `uv run python scripts/harness.py --stage` | always | stage + story/activity summary |
| `uv run python scripts/harness.py --planning` | planning | planning structure, planning docs (non-placeholder), puml balance, backlog validity, docsgen configured |
| `uv run python scripts/harness.py --fast` | development iteration | self-test, ruff (changed), docs |
| `uv run python scripts/harness.py --changed` | development iteration | self-test, ruff/ty/compile/license/docstrings/doc-first/tests(targeted), docs |
| `uv run python scripts/harness.py --activity ACT-x` | close activity | iteration + docsgen + touches scope |
| `uv run python scripts/harness.py --story US-x` | close story | full gates + docsgen + user approval check |
| `uv run python scripts/harness.py --schedule [US-x]` | development | compute batches from dependencies/touches |
| `uv run python scripts/harness.py --claim ACT-x` | before executor edits | register claim (batch must be valid) |
| `uv run python scripts/harness.py --approve-story US-x --by <name>` | after evidence | record user approval |
| `uv run python scripts/harness.py --explain` | inspect | print gate set |

## Gates (project)

- **self-test**: `uv run pytest -q tests/test_harness_lib.py`
- **format/lint**: `uv run ruff check .` / `uv run ruff format --check .`
- **types**: `uv run ty check src`
- **compile**: `uv run python -m compileall -q src`
- **license**: Apache header in `src/**/*.py`
- **docstrings/doc-first**: public functions documented; api-reference not placeholder when public API exists
- **tests**: `uv run pytest -q` (full) or targeted
- **docsgen**: `uv run --group docs zensical build --clean`
- **touches scope**: changed files must be inside the activity's declared `touches`

## Exit codes

- `0` green
- `1` failed / blocked
- `3` story gates green, but user approval missing (boundary, not failure)

## Notes

- Do not run `--story` after every edit. Use `--fast` / `--changed` during iteration.
- Do not edit while a gate runs.
- Planning rejects development-only commands as `[BLOCKED]`.
