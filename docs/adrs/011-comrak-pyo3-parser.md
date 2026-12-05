# ADR-011: Adopt comrak + PyO3 as the Markdown parser

> **Superseded in part by [ADR-015](015-single-comrak-parser.md).** The comrak
> adoption stands. The `markdown-it-py` fallback, the `AMAIL_PARSER` selector
> and the "keep `markdown-it-py`" follow-up are historical: comrak is now the
> only parser.

## Status

Accepted. Parser-selection and fallback details superseded by
[ADR-015](015-single-comrak-parser.md).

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

Adopt `comrak` through a PyO3 extension:

- Build the extension with `maturin`.
- Keep the **segmenter and linter in Python**; the compiled layer parses only.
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
- Source positions come from the comrak AST instead of regex/substring mapping.

Negative / risks:

- Compiled build and wheel matrix complexity (maturin, PyO3, platforms).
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

## Follow-up (2026-12-05): renamed to the engine, and installed by default

The parser is a regular dependency instead of an optional extra, and its names
now say **which engine** it wraps instead of **how** it is built:

- Python distribution: `amail-md-comrak`, imported as `amail_md_comrak`.
- Rust crate: `[package] name` and `[lib] name` are both `amail_md_comrak`.
- `AMAIL_PARSER` accepts `auto` (default), `comrak` and `markdown-it`. The old
  `native` value is removed with no alias; it never had production users.

Why the rename: "native" described the packaging mechanism, not the parser, and
read as if the crate were a from-scratch native parser. The code wraps the
`comrak` crate in a PyO3 extension, so naming it for the engine is honest and
keeps the option self-explanatory in configuration. "PyO3 extension" and
"compiled wheel" are used where the mechanism matters.

`amail-md-comrak>=0.1.0` is listed in `[project.dependencies]` and resolved from
`crates/comrak_parser` through `[tool.uv.sources]`, so `uv sync` builds and
installs `amail_md_comrak` in the project venv. `AMAIL_PARSER=auto` therefore
resolves to `ComrakParser` in a normal install. `markdown-it-py` stays as the
fallback and is only used when the compiled wheel is unavailable or when
`AMAIL_PARSER=markdown-it` is set explicitly.

The decision to adopt comrak + PyO3, and the parity/build risks listed above,
are unchanged; only the names and the packaging default moved.

