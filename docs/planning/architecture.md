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
- **Formatter** (`core/services/formatter`): block-aware canonicalizer over raw
  Markdown. It splits off the YAML frontmatter, groups the body into typed blocks
  (fence, heading, table, list, paragraph) and re-emits them in one house style;
  inline normalization runs only on non-code text. It reuses the same canonical
  rules as the render pipeline but does not call the parser, so its output does
  not depend on parser selection and it adds no new dependency. Frontmatter and
  fenced-code content are copied byte-for-byte. See
  `docs/planning/contracts.md` for the rules and guarantees.
- **MJML renderer** (`infrastructure/adapters/mjml`): per-element node
  renderers registered in a registry; `compile_mjml` assembles MJML and calls
  `mrml.to_html`.
- **Models** (`core/models`): `EmailStructure` dataclasses (one per supported
  element) and lint error models.

See `docs/planning/c4/component.puml`.

## Diagram rendering

The C4 diagrams are rendered with PlantUML's **bundled C4 stdlib**, included as
`<C4/C4_Context>`, `<C4/C4_Container>` and `<C4/C4_Component>` rather than a
remote C4-PlantUML `master` URL (`https://.../C4-PlantUML/master/C4_*.puml`). This keeps
rendering offline, reproducible and warning-free: it needs no network access
and always resolves the C4 macros to the version shipped with the pinned
PlantUML release.

The upstream `master` branch of C4-PlantUML still declares some variables
without the `$` prefix (`NEW_C4_STYLE`, `ROUNDED_STYLE`, `NO_LAY_ROTATE`), which
the current PlantUML engine flags with a yellow "declared without '$' ... is
deprecated" note on every rendered diagram. Because that is an upstream bug in
the diagram's include chain — not in our diagram body — the fix is to consume
the bundled stdlib instead of the remote `master` include.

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

Format flow (Markdown -> canonical Markdown), an alternate entry that does not
use the parser:

1. Host calls `format_markdown(source)` (or the `amail-md format` CLI command).
2. The public API delegates to the formatter engine.
3. The engine splits the YAML frontmatter from the body (if present), keeping
   the block byte-for-byte.
4. It groups the body into typed blocks (fence, heading, table, list, paragraph)
   and re-emits each block with one explicit rule: structural spacing,
   heading/list/table normalization, and canonical inline markers on non-code
   text. Fenced-code content is copied unchanged.
5. The frontmatter (unchanged) and the formatted body are reassembled and the
   canonical Markdown is returned.

The formatter reuses the canonical rules shared with the render pipeline but
does not call the parser, so parser selection (`AMAIL_PARSER`) does not affect
its output.

See `docs/planning/sequences/formatter-flow.puml`.

## Boundaries and dependency rule

- `core` defines models and ports; it must not import infrastructure.
- `infrastructure` implements ports and depends on external libs (native
  comrak wheel, markdown-it-py fallback, mrml).
- `__init__` (public API) may wire core + infrastructure for convenience.
- Registries (segmenter builders, MJML nodes) are explicit maps; adding a new
  element means adding a model, a builder, a node renderer, and registering it.
