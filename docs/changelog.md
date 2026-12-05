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

### Changed

- Renamed the comrak parser wheel and extension from `amail-md-native` /
  `amail_md_native` to `amail-md-comrak` / `amail_md_comrak`, and replaced
  `AMAIL_PARSER=native` with `AMAIL_PARSER=comrak` (no alias). The workflow is
  now `.github/workflows/comrak-parser.yml`.
