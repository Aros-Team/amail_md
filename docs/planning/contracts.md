# Contracts — amail-md

## Public Python API (library contract)

### `verify_markdown(source: str) -> list[ValidationError]`

- **Input:** Markdown source string (may include YAML frontmatter in future).
- **Output:** list of `ValidationError` (empty means no findings).
- **Error model:** `ValidationError` has `line`, `column`, `code`, `message`,
  `suggestion`, `severity` (`"error" | "warning"`).
- **Current behavior:** regex-based checks for relative URLs (links/images/
  buttons) and missing image alt text. (Planned refactor to segmenter-based
  rules — see backlog US-001/US-003.)

### `markdown_to_email(source: str) -> dict[str, Any]`

- **Input:** Markdown source string.
- **Output:** dict with keys:
  - `html` (str): email-safe HTML.
  - `text` (str): currently the original source (plain-text rendering is a
    future concern).
  - `meta` (dict): parsed frontmatter metadata (currently placeholder `{}`).
  - `warnings` (list): lint/parse warnings (currently placeholder `[]`).
- **Stability:** key names are the public contract; values may become richer
  as US-002 is implemented.

## Internal pipeline contract

- `MarkdownItParser.parse(source) -> list[GenericToken]` (port-backed adapter).
- `segment(tokens) -> list[EmailStructure]` produces typed element objects.
- `compile_mjml(elements) -> str` renders MJML via registry and compiles with
  `mrml.to_html()`.
- Each element type must be registered in both segmenter builder registry and
  MJML render registry; missing renderer is a hard error (`NotImplementedError`).

## CLI contract

- Entry point: `amail-md` (`amail_md.cli:main`).
- Current implementation uses `argparse` (migration to `typer` is planned,
  US-004). Commands/flags should remain user-compatible unless a story changes
  them explicitly.

## Non-contracts / notes

- No network API, no persistence schema.
- MJML output structure is an internal implementation detail; HTML output is
  the observable contract.
