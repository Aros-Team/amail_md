# Backlog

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
- value: the linter operates on the same parsed/segmented structure as the rest of the pipeline, eliminating regex drift (e.g. button syntax) and making rules easier to extend.
- acceptance:
  - `verify_markdown()` uses the segmenter pipeline (parse -> segment -> lint rules) instead of raw-text regex.
  - Lint rules operate on `EmailStructure` objects.
  - Button detection uses the same syntax as the segmenter (`{.button}`).
  - Existing tests pass.
- open questions:
  - Should the public `verify_markdown()` signature change, or remain backward-compatible?

---

## US-002 — Configure and surface meta/warnings in `markdown_to_email`

- status: pending
- value: callers receive parsed frontmatter metadata and lint warnings from the single-call render API.
- acceptance:
  - `markdown_to_email()` parses YAML frontmatter into `meta` (subject, preheader, etc.).
  - Theme resolution works with frontmatter config.
  - Linter warnings are collected in `result['warnings']`.
- open questions:
  - What is the frontmatter schema (required vs optional keys)?
  - How should theme resolution interact with the `theme` argument?

---

## US-003 — Complete the planned linter error codes

- status: pending
- value: authors get actionable diagnostics for the common structural mistakes documented in linter.md.
- acceptance:
  - Planned error codes are implemented (BUTTON_MISSING_TEXT, IMAGE_MISSING_SRC, HEADING_INVALID_LEVEL, TABLE_EMPTY, CODE_BLOCK_UNSUPPORTED, LINK_EMPTY_TEXT, BUTTON_TEXT_LONG, HEADING_EMPTY, PARAGRAPH_EMPTY).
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
  - `render` outputs HTML by default and `--text` for text/plain; help text matches behavior.
  - `typer` optional dependency works (`pip install amail-md[cli]`).
- open questions:
  - Should the command name/entry point change?

---

## How to add a story

1. Append a `## US-00N — Title` section.
2. Fill `status`, `value`, `acceptance` and `open questions`.
3. Do not write activities or tasks here; that is the orchestrator's job.

## US-005 — Migrate type checking from mypy to ty (Astral)

- status: done
- value: faster, modern type checking aligned with the uv/Astral toolchain.
- acceptance:
  - Dev dependency uses `ty` instead of `mypy`.
  - `tool.mypy` config removed/replaced with `tool.ty` as needed.
  - Harness gates run `uv run ty check src` (not mypy).
  - AGENTS/docs/harness references updated to ty.
  - `uv run ty check src` passes on current codebase.
- open questions:
  - None (pre-approved by user).
