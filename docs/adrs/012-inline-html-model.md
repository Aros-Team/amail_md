# ADR-012: Paragraph and Heading carry email-safe inline HTML

## Status

Accepted

## Date

2026-12-05

## Context

Today `Paragraph(text=...)` and `Heading(level=..., text=...)` store the raw
Markdown source of their inline content. `_inline_text` in the segmenter engine
returns the markdown-it inline token's `content`, which keeps the original
markers (`**bold**`, `~~strike~~`, `[label](url)`), and the MJML nodes emit that
string verbatim inside `<mj-text><p>...</p></mj-text>` or the heading tag.

The practical result is that inline formatting is not honored. `**bold**`
renders as the literal characters `**bold**`, `~~strike~~` as `~~strike~~`, and
inline links/code are never turned into HTML. Inline semantics exist in the
parser token stream (children such as `strong_open`, `em_open`, `del_open`,
`code_inline`, `link_open`, `link_close`, `softbreak`, `hardbreak`) but the
segmenter discards them and keeps the flat source string.

We already commit to a typed, parser-agnostic pipeline: the parser produces
`GenericToken` trees (`ADR-010`), the segmenter builds email elements, and the
MJML renderer emits the final HTML. The model should reflect the semantic
content we actually want to render, not the Markdown syntax that produced it.

## Decision

`Paragraph.text` and `Heading.text` will carry **email-safe inline HTML**
instead of raw Markdown. A dedicated inline serializer converts the parser's
inline token children into that HTML before the element builder runs.

Allowed output is a small, explicit subset of inline tags. The serializer:

- walks the inline token children (not the flat `content` string);
- emits `strong`, `em`, `del`, `code`, `a` (with `href`, and `mailto:` for
  autolinks) and the text inside them;
- converts soft and hard breaks to `<br>` / newline as appropriate;
- HTML-escapes all text content (`&`, `<`, `>`, and quotes in attributes) and
  emits only the known inline tags listed above;
- never passes through arbitrary user-supplied HTML.

Nested formatting composes naturally because the serializer recurses over the
token tree, so `**a _b_ c**` becomes `<strong>a <em>b</em> c</strong>`.

The MJML paragraph and heading nodes then place the already-escaped inline HTML
inside their block wrappers. The linter keeps operating on the typed structure
and may inspect either the visible text content or the inline HTML of these
elements.

## Consequences

Positive:

- Inline formatting (`**bold**`, `~~strike~~`, `_em_`, `` `code` ``, links,
  autolinks) renders as real email HTML instead of literal Markdown markers.
- The element model states what is rendered; downstream nodes stay simple.
- A single serializer is the only place that produces inline HTML, so the
  allowed tag set and escaping rules are auditable in one file.
- The parser-agnostic `GenericToken` boundary is preserved: the serializer
  consumes tokens, not a specific parser API.

Negative / trade-offs:

- Model semantics change: `text` is now inline HTML, not Markdown. Tests,
  docstrings and any code that treated `text` as plain Markdown must be updated.
- Escaping must be covered by tests; a regression here becomes an HTML
  injection or a visible `&amp;` bug.
- Linter rules that inspect content need to be aware that `text` may contain
  inline tags.
- No raw HTML passthrough by default. This differs deliberately from tools such
  as `emailmd`, which allow embedded HTML. We choose safety: untrusted Markdown
  cannot inject inline scripts, styles or event handlers. Raw HTML support can
  be added later as a separate, explicit, sanitized opt-in.

## Alternatives considered

- **Keep raw Markdown and render it at MJML time.** Rejected: it pushes parser
  semantics into the MJML adapter, duplicates formatting logic per node and
  keeps the model dishonest about its rendered content.
- **Use a full HTML sanitizer (e.g. bleach/`nh3`) on the output.** Rejected as
  the primary mechanism: we do not need to accept arbitrary HTML in the first
  place. A sanitizer is the right tool only if raw HTML passthrough is ever
  added, and then it would still be layered on top of this escaping policy.
- **Allow raw HTML passthrough like `emailmd`.** Rejected for now: it expands
  the attack surface and the test matrix (client-specific HTML quirks) before a
  documented need exists.
- **Format at the block level with a Markdown-to-HTML library.** Rejected: it
  bypasses the token model, re-parses content, and couples rendering to a second
  Markdown implementation.
