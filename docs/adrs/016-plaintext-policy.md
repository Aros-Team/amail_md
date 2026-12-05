# ADR-016: Render a real `text/plain` from the email structure

## Status

Accepted

## Date

2026-12-05

## Context

`markdown_to_email(source)` returns a `text` field that today is the original
Markdown source verbatim. The library advertises a **dual output** (HTML plus
`text/plain`), and the CLI exposes `amail-md render --text`, but neither gives
the user plain text: it is the input document again, including YAML
frontmatter, Markdown markers (`#`, `**`, `[label](url)`, pipe tables) and
`:::` directives. Sending that value as the `text/plain` part of an email is
worse than sending nothing: clients show raw syntax, and directive lines leak
internal container markup.

The render pipeline already produces a typed `EmailStructure` tree (paragraphs,
headings, lists, tables, code, quotes, columns, footnotes, and so on) from the
single comrak parser (ADR-015). The plaintext part should be derived from that
same semantic model, so the HTML and text parts cannot disagree about the
document. ADR-012 changed `Paragraph.text` and `Heading.text` to carry
email-safe inline HTML, so the plaintext renderer must flatten that inline HTML
back to text rather than copy the author's Markdown.

This ADR fixes the exact output contract so the implementation (ACT-02) and its
tests have a single source of truth.

## Decision

`markdown_to_email(...)["text"]` is **rendered plaintext** built from the typed
`EmailStructure` elements produced by the segmenter. It is **not** the source,
**not** the rendered HTML with tags stripped, and **not** a second Markdown
parse. Frontmatter is configuration only and is **never** included in `text`;
only the body is rendered.

The renderer is a pure function of the element tree: same input, same bytes.
Output is deterministic byte-for-byte, uses `\n` line endings, has no leading or
trailing blank lines, and ends with exactly one `\n`.

### Wrapping

- Prose (headings, paragraphs, list items, quotes, image and button lines) is
  wrapped to a **72-column** width.
- Wrapping is `textwrap`-style: whitespace is collapsed, long words are **not**
  broken (`break_long_words = False`) and hyphens are **not** split
  (`break_on_hyphens = False`), so URLs and identifiers stay intact.
- Table rows and code blocks are **never** wrapped; a long row or code line may
  exceed 72 columns.
- For quotes and list items the prefix counts toward the 72 columns; wrapped
  continuation lines are indented to align under the text.

### Element rules

| Element | Plaintext rendering |
|---|---|
| `Heading` | Visible text only, on its own line (no `#`, no underline). |
| `Paragraph` | Inline content flattened to text, wrapped to 72 columns. |
| Inline `strong` / `em` / `del` | Text kept, formatting markers removed. |
| Inline `code` | Text kept, backticks removed. |
| Inline link / `Link` / `Button` | `text (href)`; when the visible text already equals the URL (autolink), the URL is emitted once. |
| Inline line break (`<br>` / soft break) | Collapsed to a single space before wrapping. |
| `List` (unordered) | One item per line, `- ` prefix. |
| `List` (ordered) | One item per line, sequential `1. `, `2. `, ... prefixes. |
| `List` (task item) | `- ☑ ` for checked, `- ☐ ` for unchecked (no `[x]` Markdown). |
| `Quote` | Each line prefixed `> `, wrapped to 72 columns including the prefix. |
| `Table` | One line per row: header cells first, then data rows; cells separated by a literal tab. No alignment row, no pipe characters, no wrapping. |
| `Code` | Each line indented by four spaces; no fence, no language label, no highlighting, no wrapping; blank lines preserved. |
| `Divider` | A line containing `---`. |
| `Spacer` | Contributes one extra blank line; emits no text. |
| `Columns` | Cells flattened in reading (source) order: each column's children are rendered as blocks, columns separated by one blank line. |
| `Image` | `alt (src)` when `alt` is non-blank, otherwise `src`. |
| Footnote reference | `[n]` in the body, using the assigned number. |
| `Footnotes` | A section at the end: one line per note, `[n] <note text>`, in number order. |

### Block joining

Blocks are joined by exactly one blank line. A `Spacer` adds a further blank
line between its neighbours. The output has no leading blank line, no trailing
blank lines, no trailing spaces and no character other than the literal tab used
between table cells.

### What the output must never contain

- No HTML tags (no `<p>`, `<a>`, `<strong>`, ...).
- No Markdown control syntax: no `#` heading markers, no `**`/`_` emphasis, no
  backticks, no `[text](url)`, no pipe-table syntax, no `:::` directives.
- No frontmatter (`---` block is dropped). The `---` produced by a `Divider`
  element is content, not frontmatter.
- Bracketed footnote markers (`[1]`), literal URLs and the `---` divider are
  content, not syntax.

## Consequences

Positive:

- The `text` part finally honours the dual-output promise: a readable,
  send-ready plaintext alternative derived from the same structure as the HTML.
- Rendering from `EmailStructure` keeps HTML and text in lockstep; a new element
  is rendered for both or for neither, and there is no second Markdown parse.
- 72-column prose with intact URLs matches common `text/plain` expectations and
  mail-client defaults.
- Deterministic bytes make the output trivial to snapshot-test and to compare in
  CI, including the exported playground fixtures.

Negative / trade-offs:

- The plaintext renderer is a new element-visitor that must stay in sync with
  the `EmailStructure` subclasses; a new element without a plaintext rule is a
  contract gap.
- Inline HTML must be flattened back to text, so the renderer needs a small
  HTML-to-text step that understands only the allowed inline subset (ADR-012).
- `Columns` lose their side-by-side layout and become sequential blocks; that is
  intentional for plaintext but is a visible semantic reduction.
- Tables become tab-separated lines, so column alignment is lost; readability
  depends on the receiving client rendering tabs consistently (usually 8
  columns).

## Alternatives considered

- **Keep the source passthrough (status quo).** Rejected: it is not plaintext;
  it leaks frontmatter, Markdown markers and `:::` directives, and it makes the
  dual-output claim false.
- **Strip tags from the rendered HTML.** Rejected: HTML carries layout wrappers,
  inline styles, table scaffolding and column markup; stripping produces
  whitespace noise, loses reading-order control and couples text to the MJML
  output instead of the semantic model.
- **Render from the Markdown source with a second pass.** Rejected: it
  re-introduces Markdown parsing outside the single comrak/segmenter pipeline
  (ADR-015), has to re-implement directives and GFM semantics, and can diverge
  from the HTML.
- **Use a third-party Markdown-to-text library.** Rejected: another dependency,
  another semantics to reconcile, and no awareness of the email-only
  `spacer`/`columns` elements or the theme-frontmatter boundary.

## Links

- Story: `US-022` — Generar `text/plain` real en `markdown_to_email`.
- Related: ADR-002 (EmailStructure root), ADR-012 (inline HTML model),
  ADR-014 (`:::` containers), ADR-015 (comrak is the only parser).
- Contract and worked example: `docs/planning/contracts.md`.
