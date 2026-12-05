# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Initial project structure
- MkDocs + Material documentation
- ADRs for key architectural decisions
- `format_markdown` library function to normalize Markdown to the canonical
  house style (idempotent, semantics-preserving, frontmatter and fenced-code
  content preserved byte-for-byte).
- `amail-md format` CLI command with stdout default, `--write` and `--check`.
- GFM inline rendering: `Paragraph` and `Heading` now carry email-safe inline
  HTML (strong, emphasis, strikethrough, inline code, links, autolinks, line
  breaks) instead of raw Markdown.
- GFM task lists rendered with accessible text-glyph checkboxes (never
  `<input>` or images).
- GFM footnotes: superscript references plus an ordered footnote section with
  backlinks, numbered by first-reference order. `Footnote` and `Footnotes` are
  public types.
- GFM tables with per-column alignment and inline formatting inside cells.
- Optional code highlighting through the `amail-md[highlight]` extra (Pygments)
  with inline styles, a fixed light theme, a language allowlist, and plain
  `<pre><code>` fallback plus warnings.
- Highlight warnings `CODE_HIGHLIGHT_UNAVAILABLE` and
  `CODE_HIGHLIGHT_UNSUPPORTED_LANGUAGE` in `markdown_to_email`'s `warnings`
  output.

### Changed

- Renamed the comrak parser wheel and extension from `amail-md-native` /
  `amail_md_native` to `amail-md-comrak` / `amail_md_comrak`, and replaced
  `AMAIL_PARSER=native` with `AMAIL_PARSER=comrak` (no alias). The workflow is
  now `.github/workflows/comrak-parser.yml`.
