#!/usr/bin/env python3
# Copyright 2026 Aros Team
# Licensed under the Apache License, Version 2.0
"""
Create the local harness tracking structure for amail-md.

Creates, only if missing:
  - .harness/state.json      (stage=planning)
  - .harness/claims/
  - activities.json          (empty plan with schema ref)
  - BACKLOG.md               (user stories)
  - progress/current.md
  - progress/history.md
  - progress/explore/.gitkeep
  - docs/planning/{adr,c4,sequences}/
  - docs/harness/activities.schema.json

It never overwrites existing files.

Run with: uv run python scripts/build_harness.py
"""

from __future__ import annotations

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
HARNESS_DIR = PROJECT_ROOT / ".harness"

STATE = {
    "project": "amail-md",
    "description": "Markdown email tool",
    "stage": "planning",
    "startedAt": None,
    "approvedBy": None,
}

BACKLOG_MD = """# Backlog

> User stories live here. Write them coarse: a want, the value behind it, and
> the acceptance bullets you already know. Open questions are expected.
>
> The orchestrator derives activities and tasks from a story **only after you
> pick it**. Do not pre-decompose the whole backlog.
>
> Status: `pending` | `active` | `awaiting-approval` | `done` | `dropped`
> Exactly one story may be `active` at a time.

---

## US-001 — Refactor linter to use the segmenter pipeline

- status: pending
- value: linter operates on the same parsed/segmented structure as the rest
  of the pipeline, eliminating regex drift and making rules easier to extend.
- acceptance:
  - `verify_markdown()` uses segmenter pipeline (parse -> segment -> lint rules)
    instead of raw-text regex.
  - Lint rules operate on `EmailStructure` objects.
  - Button detection uses the same syntax as the segmenter (`{.button}`).
  - Existing tests pass.
- open questions:
  - Should `verify_markdown()` signature change, or remain backward-compatible?

---

## US-002 — Configure and surface meta/warnings in `markdown_to_email`

- status: pending
- value: callers receive parsed frontmatter metadata and lint warnings from the
  single-call render API.
- acceptance:
  - `markdown_to_email()` parses YAML frontmatter into `meta`.
  - Theme resolution works with frontmatter config.
  - Linter warnings are collected in `result['warnings']`.
- open questions:
  - What is the frontmatter schema (required vs optional keys)?
  - How should theme resolution interact with the `theme` argument?

---

## US-003 — Complete the planned linter error codes

- status: pending
- value: authors get actionable diagnostics for common structural mistakes
  documented in linter.md.
- acceptance:
  - Planned error codes are implemented (see linter.md / backlog story).
  - Each code has a lint rule operating on `EmailStructure` and tests.
- open questions:
  - Which codes are errors vs warnings?
  - Depends on US-001 (linter refactor) being settled.

---

## US-004 — Migrate CLI to typer

- status: pending
- value: the CLI matches the declared optional dependency and has clear, accurate UX.
- acceptance:
  - CLI uses `typer` instead of `argparse`.
  - `render` outputs HTML by default and `--text` for text/plain;
    help text matches behavior.
  - `typer` optional dependency works (`pip install amail-md[cli]`).
- open questions:
  - Should the command name/entry point change?

---

## How to add a story

1. Append a `## US-00N — Title` section.
2. Fill `status`, `value`, `acceptance` and `open questions`.
3. Do not write activities or tasks here; that is the orchestrator's job.
"""

CURRENT_MD = """# Current Session

## Stage

- planning | development

## Story

- ID:
- Title:
- Status:

## Activity

- ID:
- Name:
- Depends on:
- Touches:

## Batch

- Batch:
- Claims:
- Parallel agents:

## Documentation step

- Decision recorded:
- ADR:
- Docstrings:

## Plan

## Notes

## Blockers

## Approval

- Requested at:
- Approved by:
"""

HISTORY_MD = """# Session History

> Append-only durable record. Keep the live state in `current.md`.
> One entry per closed story and per stage transition.

---
"""


def ensure(path: Path, content: str) -> None:
    """Create file with content if missing."""
    rel = path.relative_to(PROJECT_ROOT)
    if path.exists():
        print(f"exists  {rel}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"created {rel}")


def ensure_dir(path: Path) -> None:
    """Create directory if missing."""
    rel = path.relative_to(PROJECT_ROOT)
    if path.exists():
        print(f"exists  {rel}/")
        return
    path.mkdir(parents=True, exist_ok=True)
    print(f"created {rel}/")


def main() -> None:
    """Create harness structure."""
    print("Initializing amail-md harness structure")
    state_path = HARNESS_DIR / "state.json"
    activities_path = PROJECT_ROOT / "activities.json"
    backlog_path = PROJECT_ROOT / "BACKLOG.md"

    ensure_dir(HARNESS_DIR)
    ensure(state_path, json.dumps(STATE, indent=2, ensure_ascii=False) + "\n")
    ensure_dir(HARNESS_DIR / "claims")
    ensure(
        activities_path,
        json.dumps(
            {
                "$schema": "./docs/harness/activities.schema.json",
                "project": "amail-md",
                "description": "Markdown email tool",
                "activities": [],
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
    )
    ensure(backlog_path, BACKLOG_MD)
    ensure(PROJECT_ROOT / "progress" / "current.md", CURRENT_MD)
    ensure(PROJECT_ROOT / "progress" / "history.md", HISTORY_MD)
    ensure(PROJECT_ROOT / "progress" / "explore" / ".gitkeep", "")
    ensure_dir(PROJECT_ROOT / "docs" / "planning" / "adr")
    ensure_dir(PROJECT_ROOT / "docs" / "planning" / "c4")
    ensure_dir(PROJECT_ROOT / "docs" / "planning" / "sequences")
    ensure_dir(PROJECT_ROOT / "docs" / "harness")

    print()
    print("Next:")
    print("  1. Write docs/planning/* and BACKLOG.md (PLANNING stage).")
    print("  2. uv run python scripts/harness.py --planning")
    print("  3. Ask the user, then: --start-dev --user-approved --by <name>")
    print("  4. Pick a story, set it to `status: active`, then: --schedule")


if __name__ == "__main__":
    main()
