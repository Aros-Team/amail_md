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

- A small public API (`verify_markdown`, `markdown_to_email`) for validation
  and rendering.
- A predictable, typed internal pipeline (parse -> segment -> render MJML ->
  compile HTML) that can be extended with new content elements.
- Email-safety by construction: output is produced via MJML/MRML rather than
  ad-hoc HTML string assembly.

## Out of scope (current)

- Sending email (no SMTP/ESP integration).
- Full frontmatter/configuration resolution (planned; `meta`/`warnings` are
  currently placeholders in the public result).
- A complete lint rule set (only a small subset is implemented today).
- Template storage, personalization engines, or campaign management.

## Current status

The core pipeline works for the supported elements (headings, paragraphs,
links, images, buttons, lists, quotes, code blocks, tables, dividers,
spacers, columns). Some planned features exist as backlog stories (linter
refactor to the segmenter pipeline, configurer/warnings, missing lint codes,
CLI migration to Typer).
