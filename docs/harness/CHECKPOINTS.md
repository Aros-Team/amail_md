# Checkpoints — amail-md

Use these checkpoints to confirm the harness migration and workflow are in a good state.

## C1 — Stage and engine

- [ ] `uv run python scripts/harness.py --stage` reports `planning` (or expected stage).
- [ ] `uv run pytest -q tests/test_harness_lib.py` passes.
- [ ] `.harness/state.json` exists and is tracked.

## C2 — Planning foundation

- [ ] `BACKLOG.md` exists with valid stories.
- [ ] `docs/planning/overview.md`, `architecture.md`, `stack.md`, `structure.md`, `contracts.md` exist (non-placeholder).
- [ ] `docs/planning/adr/README.md` and ADRs exist.
- [ ] `docs/planning/c4/*.puml` and `docs/planning/sequences/*.puml` are balanced.
- [ ] `uv run python scripts/harness.py --planning` is green.

## C3 — Agent contract

- [ ] `AGENTS.md` reflects two-stage model and Python commands.
- [ ] `.opencode/agent/main-orchestrator.md` and `task-executor.md` exist.
- [ ] `.opencode/agent/implementation-reviewer.md` is removed.
- [ ] `.opencode/plugins/harness-guard.js` exists.
- [ ] `opencode.json` exists.

## C4 — Tracking

- [ ] `activities.json` and `progress/current.md` are ignored.
- [ ] `.harness/state.json`, `BACKLOG.md`, `docs/planning/**`, `progress/history.md` are trackable.

## C5 — Development readiness (before --start-dev)

- [ ] Planning gates green.
- [ ] User explicitly approved start of development.
- [ ] `--start-dev --user-approved --by <name>` recorded.

## C6 — Story closure (development)

- [ ] `--activity ACT-x` green for each activity.
- [ ] `--story US-x` green.
- [ ] User approval recorded (`--approve-story`).
- [ ] Story marked done in `BACKLOG.md`; evidence in `progress/history.md`.
