# Architecture — amail-md

## System context (C4 level 1)

`amail-md` is a library embedded in a host Python application. The host passes
Markdown source in and receives HTML (and, eventually, metadata/warnings).
The library depends on `markdown-it-py` for Markdown parsing and on `mrml`
(Rust) for MJML-to-HTML compilation. There is no network service and no
database.

See `docs/planning/c4/context.puml`.

## Containers (C4 level 2)

Single deployable unit: a Python package (`amail_md`).

- **Public API** (`amail_md.__init__`, `amail_md.cli`): entry points for
  library consumers and the CLI.
- **Core** (`amail_md.core`): domain models, ports (protocols), services
  (segmenter, linter), and the orchestrator.
- **Infrastructure adapters** (`amail_md.infrastructure.adapters`): concrete
  Markdown parser (markdown-it-py) and MJML compiler/renderer (mrml).

See `docs/planning/c4/container.puml`.

## Components (C4 level 3)

- **Orchestrator** (`core/orchestrator.py`): pure function that drives the
  pipeline: parse -> segment -> build MJML -> compile HTML.
- **Ports** (`core/ports`): `MarkdownParser` protocol and `GenericToken` typed
  token model that decouple core from markdown-it.
- **Segmenter** (`core/services/segmenter`): registry + engine + per-element
  builders that transform `GenericToken` trees into `EmailStructure` objects.
- **Linter** (`core/services/linter`): rule engine over input (currently
  regex-based in the public `verify_markdown`; refactor to segmenter is a
  planned story).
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
3. `MarkdownItParser` parses source into `GenericToken` list.
4. `segment()` walks tokens and builder registry produces `EmailStructure`.
5. MJML node registry renders each element to an MJML fragment.
6. `mrml.to_html()` compiles the assembled MJML document to HTML.
7. Result returned to host.

See `docs/planning/sequences/main-flow.puml`.

## Boundaries and dependency rule

- `core` defines models and ports; it must not import infrastructure.
- `infrastructure` implements ports and depends on external libs (markdown-it,
  mrml).
- `__init__` (public API) may wire core + infrastructure for convenience.
- Registries (segmenter builders, MJML nodes) are explicit maps; adding a new
  element means adding a model, a builder, a node renderer, and registering it.
