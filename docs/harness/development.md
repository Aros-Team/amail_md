# Development Workflow — amail-md

## Stages

This repo uses two exclusive stages:

1. **PLANNING** — produce/maintain the foundation: `docs/planning/**`, `BACKLOG.md`,
   harness contract. No production code, no tests.
2. **DEVELOPMENT** — build stories selected from `BACKLOG.md`.

The stage is stored in `.harness/state.json` and only moves forward
(planning -> development) with explicit user approval.

## Planning rules

- Allowed: planning docs, backlog, AGENTS, agents, harness scripts, progress, tooling config.
- Forbidden: source code and tests (enforced by plugin and harness policy).
- Exit planning only when `uv run python scripts/harness.py --planning` is green and the user approves.

## Development loop

1. User picks a story from `BACKLOG.md`; orchestrator sets it `active`.
2. Resolve open questions before decomposition.
3. Orchestrator derives activities into `activities.json` (just-in-time, only for that story).
4. User approves the plan.
5. `--schedule` computes batches (sequential batches; parallel activities inside a batch).
6. For each batch: N executors in one message, each claims, then document -> test -> implement.
7. Orchestrator verifies each activity (`--activity ACT-x`) serially.
8. Close story with `--story US-x`; on exit 3 present evidence and get user approval.

## Documentation duty

- Decision affecting foundation/contract/flow -> ADR + update planning doc/diagram.
- New/changed public symbol -> docstring in code.
- No standalone markdown feature specs; docs generator publishes from code.

## TDD scope

TDD is story-scoped: the tests activity comes before implementation activity.
Do not demand a test for every line; demand evidence for the story behavior.
