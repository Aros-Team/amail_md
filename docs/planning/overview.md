# Overview — amail-md

## What it is

`amail-md` is a Python library that converts Markdown into email-safe HTML.
It parses Markdown, turns it into a small set of typed email content objects,
renders those objects to MJML, and compiles the MJML to HTML through `mrml`
(a Rust-backed MJML renderer). The goal is to let developers write email
content as Markdown without hand-authoring MJML.

## Who it is for

- Python developers who need to generate transactional or marketing emails
  from Markdown content.
- Projects that want an email rendering pipeline without a Node.js/MJML
  toolchain at runtime (MRML provides the MJML-to-HTML step).

## Core value

- A small public API (`verify_markdown`, `markdown_to_email`, `format_markdown`)
  for validation, rendering and canonical formatting.
- A predictable, typed internal pipeline (parse -> segment -> render MJML ->
  compile HTML) that can be extended with new content elements.
- Email-safety by construction: output is produced via MJML/MRML rather than
  ad-hoc HTML string assembly.
- GFM-aware rendering: Markdown inline formatting (bold, italic, strikethrough,
  inline code, links and autolinks) becomes email-safe inline HTML; tables,
  task lists, footnotes and emoji shortcodes are supported. Code highlighting
  is an optional extra (`[highlight]`, Pygments) that degrades to plain
  `<pre>` with a warning when unavailable.
- A canonical Markdown formatter that normalizes email source without changing
  its meaning: it rewrites whitespace and inline syntax to one house style while
  preserving frontmatter and code byte-for-byte.

## Out of scope (current)

- Sending email (no SMTP/ESP integration).
- Metadata de envío (subject, preheader, destinatarios, headers SMTP/ESP): no es responsabilidad de la librería.
- Un conjunto completo de reglas de lint (solo hay un subconjunto pequeño implementado hoy).
- Almacenamiento de plantillas, motores de personalización o gestión de campañas.

## Frontmatter (alcance)

El frontmatter YAML (cuando se soporte) es **solo para configuración de renderizado/tema del correo**
(layout, estilos, componentes, variables de plantilla). No debe usarse para metadata de envío.

## Current status

The core pipeline works for the supported elements (headings, paragraphs,
links, images, buttons, lists, quotes, code blocks, tables, dividers,
spacers, columns). The library also exposes a token-driven `format_markdown`
formatter (library function plus an optional `amail-md format` CLI command) that
canonicalizes email Markdown in place. Some planned features exist as backlog
stories (linter refactor to the segmenter pipeline, configurer/warnings, missing
lint codes, CLI migration to Typer).
