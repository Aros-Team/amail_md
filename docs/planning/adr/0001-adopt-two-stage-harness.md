# ADR 0001 — Adopt two-stage harness model

- Status: accepted
- Date: 2026-04-04

## Context

The repository had a v1 Python harness (`scripts/harness.py`) that validated
environment, base files, `activities.json` schema (old shape), session sync,
ruff, mypy, compileall, license headers, tests and docstrings. It had no stage
model, no BACKLOG/story planning flow, no parallel-batch scheduling, and no
mechanical scope enforcement. The repo also contained v1 agent roles including
an `implementation-reviewer` agent.

The project needs a clearer workflow: a planning foundation before code work,
and a development loop driven by user stories with explicit approval.

## Decision

Adopt the two-stage harness model (planning -> development) as defined by the
`harness-builder` skill, adapted to this Python/uv project:

- Keep the engine in **Python** (`scripts/harness.py` + `scripts/harness_lib.py`)
  instead of the Node `.mjs` reference engine, to match the project stack.
- Add `.harness/state.json` (tracked) for the one-way stage.
- Replace typed pre-decomposed activities with `BACKLOG.md` stories and
  just-in-time `activities.json` (local) using `storyId/dependsOn/touches`.
- Add planning foundation docs under `docs/planning/` (overview, architecture,
  stack, structure, contracts, ADRs, C4, sequences).
- Add OpenCode plugin guard (`.opencode/plugins/harness-guard.js`) and
  `opencode.json` permissions.
- Remove the agent reviewer role; user approves plan and story close.
- Require docsgen configuration (`uv run --group docs zensical build --clean`).

## Consequences

- Planning is gated and blocks source/test edits by contract/plugin.
- Development work is story-scoped with parallel batches and touches scope.
- Existing pending activities were migrated to BACKLOG stories (US-001..004);
  the old `activities.json` was archived to `/tmp/harness-backup-amail/`.
- The harness is more strict; legacy doc debt must be handled as baseline+story,
  not silent skips.
- Engine remains Python-native, consistent with `uv` and existing tooling.
