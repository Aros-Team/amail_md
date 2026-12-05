# API Reference

!!! note "Work in Progress"
    API reference will be auto-generated once the public functions are
    implemented. For now, see the [Architecture](contributing/architecture.md) page
    for the planned API surface.

---

## Functions

### `markdown_to_email`

```python
def markdown_to_email(source: str) -> dict:
    """Convert markdown to email-safe HTML.

    Takes a markdown document and returns a dict with html, text, meta,
    and optional warnings.

    Args:
        source: Markdown source with optional YAML frontmatter.

    Returns:
        Dict with 'html', 'text', 'meta', and optional 'warnings' keys.

    Example:
        ```python
        from amail_md import markdown_to_email

        result = markdown_to_email("# Hello\\n\\nWorld")
        print(result["html"])  # email-safe HTML
        print(result["text"])  # text/plain fallback
        ```
    """
```

### `verify_markdown`

```python
def verify_markdown(source: str) -> list[ValidationError]:
    """Validate Markdown and return detailed errors with suggestions.

    Parses the Markdown, builds the Email Structure, and runs validation
    rules. Returns a list of ValidationError objects with line numbers,
    error codes, and actionable suggestions.

    Args:
        source: Markdown source with optional YAML frontmatter.

    Returns:
        List of ValidationError (empty if valid).

    Example:
        ```python
        from amail_md import verify_markdown

        errors = verify_markdown("# Hello\\n\\n[Click](/relative)")
        for e in errors:
            print(f"Line {e.line}: {e.message}")
            print(f"  → {e.suggestion}")
        ```
    """
```

### `format_markdown`

```python
def format_markdown(source: str) -> str:
    """Normalize Markdown to the canonical house style.

    A pure function: it maps a Markdown string to another Markdown string
    with no I/O or hidden state. It normalizes block spacing, headings,
    lists, tables, inline emphasis and attribute lists while leaving the
    meaning of the document unchanged. Leading YAML frontmatter and the
    content of fenced code blocks are preserved byte-for-byte.

    Args:
        source: Markdown source with optional YAML frontmatter.

    Returns:
        The same document in canonical Markdown form.
    """
```

**Example:**

```python
from amail_md import format_markdown

source = "#   Title\n\n\nSome __bold__ and *italic* text.\n"
print(format_markdown(source))
# # Title
#
# Some **bold** and _italic_ text.
```

**Rule summary:**

- **Blocks:** exactly one blank line between blocks, no leading blank lines,
  exactly one trailing newline.
- **Headings:** ATX (`#`) with a single space, closing hashes removed.
- **Lists:** `-` bullets, two-space nesting, ordered lists renumbered.
- **Tables:** cells padded to column width, `>= 3` dashes, alignment preserved.
- **Inline (non-code text only):** `**bold**`, `_italic_`, `[text](url)` without
  internal padding, minimal inline-code backticks, space-separated `{.attrs}`.
- **Preserved:** YAML frontmatter and fenced-code content are copied
  byte-for-byte; prose is never hard-wrapped.

**Guarantees:**

- **Idempotent:** `format_markdown(format_markdown(x)) == format_markdown(x)`.
- **Semantically equivalent:** formatting does not change the rendered elements.
- **Parser-independent:** it reuses the shared canonical rules but never calls
  the parser, so `AMAIL_PARSER` does not affect its output.

---

### `ValidationError`

```python
@dataclass(frozen=True)
class ValidationError:
    """Detailed validation error with actionable suggestion.

    Attributes:
        line: Line number where the error occurred.
        column: Column number (0 if not applicable).
        code: Error code (e.g., BUTTON_MISSING_HREF).
        message: Human-readable error description.
        suggestion: How to fix the issue.
        severity: Error severity (error, warning, info).
    """
    line: int
    column: int
    code: str
    message: str
    suggestion: str
    severity: str  # "error" | "warning" | "info"
```

---

## GFM Support

The render pipeline honors the GitHub-Flavored Markdown constructs below end
to end (parse -> segment -> MJML -> HTML) with equivalent output from both the
default comrak parser and the markdown-it-py fallback.

### Inline formatting

`Paragraph.text` and `Heading.text` carry email-safe inline HTML, not raw
Markdown (ADR-012). The supported inline constructs are:

| Construct | Output |
|-----------|--------|
| `**bold**` | `<strong>bold</strong>` |
| `*italic*` / `_italic_` | `<em>italic</em>` |
| `~~struck~~` | `<del>struck</del>` |
| `` `code` `` | `<code>code</code>` |
| `[text](url)` | `<a href="url">text</a>` |
| Bare URL / email | `<a href="...">` (email uses `mailto:`) |
| Soft break / hard break | newline / `<br>` |

The only tags the serializer emits are `strong`, `em`, `del`, `code`, `a`
(with `href`) and `<br>`. Every piece of text content is HTML-escaped, and
attribute values are escaped including quotes. Arbitrary user HTML is never
passed through; it is rendered as escaped text.

### Strikethrough and autolinks

GFM `~~text~~` renders as `<del>text</del>`. Bare URLs and `www.` links render
as `a` elements, and email addresses use the `mailto:` scheme.

### Task lists

GFM task items (`- [ ]` / `- [x]`) are recognized and rendered as list items
whose checkbox is drawn with an accessible text glyph (`☐` / `☑`, wrapped in
`<span role="img" aria-label="...">`). Checkboxes are never rendered as
`<input>` elements or images, because email clients strip form controls and
block remote images.

### Tables

GFM tables are recognized from the pipe/header/separator syntax. The separator
row (`:---`, `:---:`, `---:`) sets per-column alignment, preserved in the
rendered table. Each cell is inline content and follows the inline HTML model
above; empty cells render empty rather than as a per-cell lint error.

### Footnotes

Footnotes are supported in two parts: a superscript-style reference in the body
(`<sup><a href="#fn-N" id="fnref-N">N</a></sup>`) and an ordered footnote
section at the end of the document, each note anchored at `id="fn-N"` with a
backlink to its reference. Notes are numbered by first-reference order, not by
the authored label. `Footnote` and `Footnotes` are public types exported from
`amail_md.email_structure`.

### Code highlighting

Highlighting is optional and provided by the `amail-md[highlight]` extra, which
adds [Pygments](https://pygments.org/). Without the extra, code blocks still
render; they are simply not colored.

When highlighting is enabled:

- Output uses **inline styles only** (no `<style>` block, no external CSS), so
  colors survive email clients.
- A fixed light theme is used.
- Only an explicit language allowlist is highlighted: `python`, `py`,
  `javascript`, `js`, `typescript`, `ts`, `html`, `xml`, `css`, `json`,
  `yaml`, `yml`, `bash`, `sh`, `shell`, `zsh`, `ksh`, `go`, `rust`, `java`,
  `csharp`, `cs`, `c#`, `php`, `ruby`, `rb`, `sql`, `diff`.
- An unset language renders plain code with no warning.

When Pygments is unavailable or the language is not allowlisted, the block
falls back to a plain `<pre><code>` block and a warning is added to the
`warnings` output. Highlighting never turns a render into a hard failure:

| Warning code | Condition |
|--------------|-----------|
| `CODE_HIGHLIGHT_UNAVAILABLE` | Pygments is not installed; plain code is rendered. |
| `CODE_HIGHLIGHT_UNSUPPORTED_LANGUAGE` | The language is outside the allowlist; plain code is rendered. |

The existing linter rule `CODE_BLOCK_UNSUPPORTED` can additionally fire for a
language outside its own supported set.

### Emoji shortcodes

Emoji shortcodes (`:smile:` and similar) are **not yet supported**: the text is
rendered literally. This is tracked as future work and is not part of the
current GFM surface.

## Email Structure Types

### Base

```python
class EmailStructure:
    """Base class for all email structure elements.

    Every email piece (paragraph, heading, button, etc.) inherits from
    this class. The segmenter produces EmailStructure instances from
    the markdown-it-py AST, and the MJML adapter renders them to
    markup via the registry pattern.
    """
```

### `Paragraph`

```python
@dataclass
class Paragraph(EmailStructure):
    """Text block. Fallback when no specific element matches.

    Attributes:
        text: Content of the paragraph as email-safe inline HTML (ADR-012).
            It may contain only strong, em, del, code, a and br tags; all
            other text is HTML-escaped. Raw Markdown markers and arbitrary
            user HTML are never stored here.
    """
    text: str
```

### `Heading`

```python
@dataclass
class Heading(EmailStructure):
    """Section heading (h1-h6).

    Attributes:
        level: Heading level (1-6).
        text: Heading content as email-safe inline HTML (ADR-012). It may
            contain only strong, em, del, code, a and br tags; all other
            text is HTML-escaped. Raw Markdown markers and arbitrary user
            HTML are never stored here.
    """
    level: int
    text: str
```

### `Button`

```python
@dataclass
class Button(EmailStructure):
    """Call-to-action button.

    Attributes:
        href: Destination URL.
        text: Button text.
        variant: Style variant (primary, secondary, success, danger, warning).
        color: Custom color (hex).
        width: Button width ("full" for 100%).
        border_radius: Border radius CSS value.
    """
    href: str
    text: str
    variant: str = "primary"
    color: str | None = None
    width: str | None = None
    border_radius: str = "8px"
```

### `List`

```python
@dataclass
class List(EmailStructure):
    """Ordered or unordered list, including GFM task items.

    Attributes:
        items: List item text as email-safe inline HTML (ADR-012), one entry
            per item.
        ordered: True if ordered list (1, 2, 3...).
        task_states: Per-item checkbox state aligned with items: True for a
            checked task item, False for an unchecked task item, None for a
            normal item. Task checkboxes render as accessible text glyphs,
            never as input elements or images.
    """
    items: list[str] = field(default_factory=list)
    ordered: bool = False
    task_states: list[bool | None] = field(default_factory=list)
```

### `Quote`

```python
@dataclass
class Quote(EmailStructure):
    """Blockquote for cited content.

    Attributes:
        text: Quote content.
    """
    text: str
```

### `Image`

```python
@dataclass
class Image(EmailStructure):
    """Responsive email image.

    Attributes:
        src: Image URL.
        alt: Alternative text.
        width: Rendered width.
        height: Rendered height.
        alignment: Image alignment (left, center, right).
        border_radius: Border radius CSS value.
    """
    src: str
    alt: str = ""
    width: str | None = None
    height: str | None = None
    alignment: str = "center"
    border_radius: str | None = None
```

### `Divider`

```python
@dataclass
class Divider(EmailStructure):
    """Horizontal rule / separator. No fields."""
```

### `Spacer`

```python
@dataclass
class Spacer(EmailStructure):
    """Vertical spacing element.

    Attributes:
        height: Spacer height (CSS value).
    """
    height: str = "24px"
```

### `Columns`

```python
@dataclass
class Columns(EmailStructure):
    """Multi-column layout container.

    Attributes:
        columns: List of ColumnCell elements.
        gap: Space between columns (CSS value).
    """
    columns: list[ColumnCell]
    gap: str = "16px"
```

### `ColumnCell`

```python
@dataclass
class ColumnCell(EmailStructure):
    """Individual column within a Columns block.

    Attributes:
        children: Elements inside this column.
    """
    children: list[EmailStructure]
```

### `Table`

```python
@dataclass
class Table(EmailStructure):
    """GFM table with column alignment.

    Attributes:
        headers: Column headers.
        rows: Table data rows.
        alignment: Per-column alignment (left, center, right).
    """
    headers: list[str]
    rows: list[list[str]]
    alignment: list[str] | None = None
```

### `Footnote`

```python
@dataclass
class Footnote:
    """One rendered footnote note.

    Attributes:
        number: One-based number assigned by first-reference order. It is the
            identifier used by both the note (#fn-<number>) and the reference
            (#fnref-<number>); the authored label is never interpolated into
            HTML or markup.
        paragraphs: Note content as email-safe inline HTML (ADR-012), one
            entry per source paragraph. Each paragraph is wrapped in <p> by
            the MJML node; inline tags inside are preserved.
    """
    number: int
    paragraphs: list[str] = field(default_factory=list)
```

### `Footnotes`

```python
@dataclass
class Footnotes(EmailStructure):
    """Ordered footnote section rendered at the end of the document.

    The engine appends a single Footnotes element after the body elements
    when at least one referenced definition exists. Notes are ordered by
    their assigned number (first-reference order) and each note links back
    to its superscript reference.

    Attributes:
        notes: Notes in reference order.
    """
    notes: list[Footnote] = field(default_factory=list)
```

### `Code`

```python
@dataclass
class Code(EmailStructure):
    """Code block with syntax highlighting.

    Attributes:
        code: Code content.
        language: Programming language for highlighting.
    """
    code: str
    language: str | None = None
```

### `Link`

```python
@dataclass
class Link(EmailStructure):
    """Hyperlink.

    Attributes:
        href: Destination URL.
        text: Link text.
    """
    href: str
    text: str
```

---

## Exceptions

```python
class AmailError(Exception):
    """Base exception for all amail-md errors."""

class ParseError(AmailError):
    """Invalid or unrepresentable Markdown input."""

class RenderError(AmailError):
    """Pipeline stage failure (library's fault, not caller's)."""

class ConfigurationError(AmailError):
    """Invalid frontmatter or theme configuration."""

class CompilerError(AmailError):
    """mrml compilation failure."""
```

---

## CLI

```bash
amail-md lint <file>       # Validate markdown email template
amail-md render <file>     # Convert markdown to HTML
amail-md format <file>     # Normalize markdown to the house style
```

### Subcommands

| Command | Description |
|---------|-------------|
| `lint` | Validate markdown and report errors with suggestions |
| `render` | Convert markdown to email-safe HTML |
| `format` | Normalize markdown to canonical house style |

### `format` flags

| Flag | Description |
|------|-------------|
| `file` | Markdown file (or `-` for stdin) |
| `--write` | Rewrite the file in place |
| `--check` | Exit `1` if the file would change, `0` if already canonical |

### `lint` flags

| Flag | Description |
|------|-------------|
| `file` | Markdown file (or `-` for stdin) |

### `render` flags

| Flag | Description |
|------|-------------|
| `file` | Markdown file (or `-` for stdin) |
| `-o`, `--output` | Output file (default: stdout) |
| `--text` | Output text/plain only |
| `--html` | Output HTML only |

**Examples:**

```bash
# Lint a template
amail-md lint input.md

# Render to stdout
amail-md render input.md

# Write to file
amail-md render input.md -o output.html

# Plain text only
amail-md render input.md --text

# Pipe from stdin
echo "# Hello" | amail-md render -
```
