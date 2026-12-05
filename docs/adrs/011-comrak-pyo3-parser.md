# ADR-011: Adopt comrak + PyO3 as the native Markdown parser

## Status

Accepted

## Date

2026-12-05

## Context

`markdown-it-py` is the current parser. Profiling showed that parsing and
tokenization dominate `verify_markdown` and `markdown_to_email`, especially for
large documents. The old regex linter was faster for validation but is not a
stable contract for a full Markdown pipeline, so going back to regex was
rejected.

A parse-only spike compared Python `markdown-it-py` with stable Rust parsers:

- `pulldown-cmark`: fastest, but event-stream oriented.
- `comrak`: CommonMark + GFM, builds an AST with source positions.

The PyO3 spike using `comrak` showed:

- parse-only: roughly 25–50x faster than `markdown-it-py`;
- with a Python list/bytes boundary: still roughly 20–50x faster;
- end-to-end `verify_markdown` estimate keeping Python segmenter/linter:
  roughly 2–7x, with parse-heavy cases higher.

`comrak` was chosen over `pulldown-cmark` because it provides an AST and source
positions close to what the segmenter/linter need.

## Decision

Adopt `comrak` through a PyO3 native extension:

- Build the extension with `maturin`.
- Keep the **segmenter and linter in Python**; the native layer parses only.
- Expose a compact token/AST stream with source positions (`line`/`column`).
- Implement `attrs` support (`{.button}`, variants, `color`) in Rust by
  post-processing the AST.
- Keep `markdown-it-py` as a temporary fallback until parity is proven.
- Build wheels for the supported platforms/Python versions in CI.

## Consequences

Positive:

- Removes the dominant Python parsing cost.
- Preserves a Python-first integration and public API.
- Keeps the existing segmenter/linter and their tests.
- Source positions come from the native AST instead of regex/substring mapping.

Negative / risks:

- Native build and wheel matrix complexity (maturin, PyO3, platforms).
- Behaviour parity must be proven for CommonMark/GFM, tables, attrs, and the
  custom elements.
- The PyO3 boundary adds a small fixed cost; compact representations (bytes or
  lists of primitives) are preferred over many small Python objects.
- `attrs` post-processing is our own maintenance surface.

## Alternatives considered

- **Keep `markdown-it-py`**: stable, but parsing remains the bottleneck.
- **Regex linter**: fast for simple checks, but unstable and not suitable for
  full Markdown semantics.
- **`pulldown-cmark`**: faster, but no AST; we would need to build and maintain
  our own tree/positions.

## Follow-up (2026-12-05): the native wheel is the default

The native extension is now a regular dependency instead of an optional extra:

- `amail-md-native>=0.1.0` is listed in `[project.dependencies]` and resolved
  from `crates/comrak_parser` through `[tool.uv.sources]`, so `uv sync` builds
  and installs `amail_md_native` in the project venv.
- `AMAIL_PARSER=auto` (the default) therefore resolves to `ComrakParser` in a
  normal install.
- `markdown-it-py` stays as the fallback and is only used when the native wheel
  is unavailable or when `AMAIL_PARSER=markdown-it` is set explicitly.

The decision to adopt comrak + PyO3, and the parity/build risks listed above,
are unchanged; only the packaging default moved from opt-in to installed.

