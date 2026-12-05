# ADR-015: comrak is the only Markdown parser

## Status

Accepted

## Date

2026-12-05

## Context

ADR-011 adopted the `comrak` crate through a PyO3 extension (`amail_md_comrak`)
and kept `markdown-it-py` as a temporary fallback until parity was proven. The
parser factory (`infrastructure/adapters/parser.py`) therefore carried two
adapters, two plugin configurations, a compatibility shim that normalized
`markdown-it` tokens to the comrak shape, and an `AMAIL_PARSER` selector
(`auto` / `comrak` / `markdown-it`).

That fallback now costs more than it returns:

- The wheel is a mandatory dependency in `pyproject.toml`, so a normal
  `uv sync` / `pip install` already builds or fetches `amail-md-comrak`. `auto`
  resolves to comrak in every supported install; the fallback only appears when
  the native extension fails to import.
- Keeping two parsers means two plugin sets, two token normalizers, twice the
  parity tests, and two ways for a GFM construct or a `:::` directive to behave.
  Every parser-dependent feature has to be implemented twice to keep the parity
  contract green.
- `markdown-it-py` + `mdit-py-plugins` are pure-Python dependencies that exist
  only to duplicate the parser we already ship. They enlarge the dependency
  surface and the install footprint for a path that is not the default.
- The fallback silently changes parser on platforms with a missing wheel, so a
  document can render differently depending on the host environment. That is
  exactly the non-determinism the library is trying to avoid.

ADR-014 also extended both parsers to emit the same `:::` directive tokens. That
doubles the directive work for a parser that is no longer selected by default.

## Decision

`comrak` (`amail_md_comrak`) is the **only** Markdown parser.

- Delete `infrastructure/adapters/markdown_parser.py` and the `markdown-it`
  directive plugin.
- `get_parser()` always returns `ComrakParser`. It checks availability and
  raises `ParserUnavailableError` with install/build guidance otherwise.
- Remove `AMAIL_PARSER`, `PARSER_ENV`, `DEFAULT_PARSER`, `PARSER_CHOICES` and
  the `selection` argument from the factory. The environment variable is
  ignored; setting `AMAIL_PARSER` no longer changes the parser and no longer
  raises on an unknown value.
- Remove `markdown-it-py` and `mdit-py-plugins` from `pyproject.toml` and
  relock `uv.lock`.
- `amail-md-comrak` is a **mandatory** dependency. A supported install either
  consumes a prebuilt wheel or builds it from source with Rust and `maturin`.
- Every parser-dependent contract (GFM, directives, positions) is defined once
  against the comrak token stream.

ADR-014 is amended: the `:::` directive scanner is implemented once in the
comrak crate, with no second implementation and no parity dimension.

## Consequences

Positive:

- One parser, one token contract, one place to implement GFM and `:::` support.
- The parser is deterministic across platforms: the same wheel produces the
  same tokens, with no silent fallback.
- Fewer dependencies (`markdown-it-py`, `mdit-py-plugins`), smaller install
  footprint, and one less token-normalization layer to maintain.
- Error reporting is explicit: a missing native extension fails immediately
  with an actionable message instead of quietly degrading.

Negative / risks:

- Platforms without a prebuilt wheel must be able to build the crate (Rust
  toolchain + `maturin`). There is no pure-Python escape hatch anymore.
- `uv sync` / `pip install` can fail on an unsupported platform; the error must
  explain how to install or build `amail-md-comrak`.
- Historical docs and benchmarks that mention the fallback are now historical
  only and must not be read as current behavior.

## Alternatives considered

- **Keep the fallback behind `AMAIL_PARSER`.** Rejected: it preserves the
  parity burden and the silent parser switch for a path that is not selected by
  default.
- **Make `amail-md-comrak` an optional extra with a hard error when missing.**
  Rejected: it moves the failure from install time to first render and keeps a
  configuration knob that has no second implementation.
- **Keep `markdown-it-py` only for tests.** Rejected: the tests would still
  assert a second parser's behavior and keep the dependency alive for no
  runtime value.

## Links

- Story: `US-021` — comrak as the only parser, `:::` containers, language
  alignment.
- Supersedes the parser-selection and fallback parts of ADR-001 and ADR-011.
- Amends ADR-014 (directive containers are comrak-only).
- Related: ADR-010 (`GenericToken` boundary), ADR-012 (inline HTML model).
