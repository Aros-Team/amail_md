# Architecture — amail-md

## System context (C4 level 1)

`amail-md` is a library embedded in a host Python application. The host passes
Markdown source in and receives HTML (and, eventually, metadata/warnings).
The library parses Markdown with the native comrak extension (`amail_md_native`,
Rust/PyO3) by default and falls back to `markdown-it-py` when the native wheel is
unavailable; it compiles MJML to HTML with `mrml` (Rust). There is no network
service and no database.

See `docs/planning/c4/context.puml`.

## Containers (C4 level 2)

Single deployable unit: a Python package (`amail_md`).

- **Public API** (`amail_md.__init__`, `amail_md.cli`): entry points for
  library consumers and the CLI.
- **Core** (`amail_md.core`): domain models, ports (protocols), services
  (segmenter, linter, formatter), and the orchestrator.
- **Infrastructure adapters** (`amail_md.infrastructure.adapters`): concrete
  Markdown parsers (native comrak by default, markdown-it-py fallback) and the
  MJML compiler/renderer (mrml).

See `docs/planning/c4/container.puml`.

## Components (C4 level 3)

- **Orchestrator** (`core/orchestrator.py`): pure function that drives the
  pipeline: parse -> segment -> build MJML -> compile HTML.
- **Ports** (`core/ports`): `MarkdownParser` protocol and `GenericToken` typed
  token model that decouple core from parser implementations.
- **Parser adapters** (`infrastructure/adapters`): `ComrakParser` converts the
  native comrak token stream (default) and `MarkdownItParser` is the fallback;
  `parser.get_parser()` selects between them from `AMAIL_PARSER` (`auto`
  prefers native). The Python segmenter and linter are parser-agnostic.
- **Segmenter** (`core/services/segmenter`): registry + engine + per-element
  builders that transform `GenericToken` trees into `EmailStructure` objects.
- **Linter** (`core/services/linter`): rule engine over input (currently
  regex-based in the public `verify_markdown`; refactor to segmenter is a
  planned story).
- **Formatter** (`core/services/formatter`): token-driven canonicalizer that
  consumes the same `GenericToken` stream as the segmenter and re-emits Markdown
  in one house style. It reuses the Parser Factory (native comrak default,
  markdown-it fallback) and adds no new dependency. Frontmatter is split off and
  rejoined unchanged; fenced code content is copied byte-for-byte. See
  `docs/planning/contracts.md` for the rules and guarantees.
- **MJML renderer** (`infrastructure/adapters/mjml`): per-element node
  renderers registered in a registry; `compile_mjml` assembles MJML and calls
  `mrml.to_html`.
- **Models** (`core/models`): `EmailStructure` dataclasses (one per supported
  element) and lint error models.

See `docs/planning/c4/component.puml`.

## Key flow

Main render flow (Markdown -> HTML):

1. Host calls `markdown_to_email(source)`.
2. Public API delegates to `markdown_to_email_parts(source)`.
3. `get_parser()` selects the parser: native comrak (`ComrakParser`) by
   default, markdown-it-py (`MarkdownItParser`) when native is unavailable or
   `AMAIL_PARSER=markdown-it`; the parser returns a `GenericToken` list.
4. `segment()` walks tokens and builder registry produces `EmailStructure`.
5. MJML node registry renders each element to an MJML fragment.
6. `mrml.to_html()` compiles the assembled MJML document to HTML.
7. Result returned to host.

See `docs/planning/sequences/main-flow.puml`.

Format flow (Markdown -> canonical Markdown), an alternate entry that shares the
parser factory:

1. Host calls `format_markdown(source)` (or the `amail-md format` CLI command).
2. Public API splits the YAML frontmatter from the body (if present).
3. `get_parser()` selects the parser (native comrak by default, markdown-it
   fallback) and returns a `GenericToken` list for the body.
4. The Formatter engine walks the token stream and re-emits Markdown: structural
   spacing, heading/list/table normalization, and canonical inline emphasis.
5. Public API reassembles frontmatter (unchanged) + formatted body and returns
   the canonical Markdown.

See `docs/planning/sequences/formatter-flow.puml`.

## Boundaries and dependency rule

- `core` defines models and ports; it must not import infrastructure.
- `infrastructure` implements ports and depends on external libs (native
  comrak wheel, markdown-it-py fallback, mrml).
- `__init__` (public API) may wire core + infrastructure for convenience.
- Registries (segmenter builders, MJML nodes) are explicit maps; adding a new
  element means adding a model, a builder, a node renderer, and registering it.
