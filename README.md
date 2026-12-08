# amail-md

**Markdown to email-safe HTML. No Node.js. No MJML to write. Just Markdown.**

[![Tests](https://github.com/Aros-Team/amail_md/actions/workflows/tests.yml/badge.svg)](https://github.com/Aros-Team/amail_md/actions/workflows/tests.yml)
[![Docs](https://github.com/Aros-Team/amail_md/actions/workflows/docs.yml/badge.svg)](https://aros-team.github.io/amail_md/docs/)
[![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-Apache%202.0-green.svg)](LICENSE)

**Try it:** [playground](https://aros-team.github.io/amail_md/) ·
[docs](https://aros-team.github.io/amail_md/docs/)

---

## The Problem

Email HTML is a nightmare. Clients render differently, `<style>` blocks get stripped, div-based layouts break, and MJML requires a Node.js runtime just to compile templates.

Most developers end up either hand-crafting fragile HTML strings or pulling in heavy dependencies that don't fit a Python-native workflow.

## The Solution

amail-md takes a different approach: you write Markdown, and get email-safe HTML back. The library handles the hard parts internally:

- **Markdown parsing** via the [comrak](https://github.com/kivikakk/comrak) parser (a PyO3 extension), the only parser
- **MJML compilation** via [mrml](https://github.com/jolim/mrml) (Rust, no Node.js required)
- **Dual output** -- HTML + text/plain in a single call
- **Deterministic** -- same input always produces the same output

```python
from amail_md import markdown_to_email

md = """
---
subject: Monthly Newsletter
---

# Hello World

This is **bold** and this is *italic*.

- Item 1
- Item 2
"""

result = markdown_to_email(md)
print(result["html"])   # email-safe HTML
print(result["text"])   # rendered text/plain (frontmatter excluded)
```

`result["text"]` for that document (prose wraps at 72 columns, links render as
`text (URL)`):

```text
Hello World

This is bold and this is italic.

- Item 1
- Item 2
```

## Features

| Feature | Description |
|---------|-------------|
| **Deterministic** | Pure functions, same input always yields the same output |
| **Email-first** | Inline styles, table-based layout, responsive via MJML |
| **Dual output** | HTML plus a real text/plain part rendered in one pass |
| **Formatting** | `format_markdown` normalizes Markdown to a canonical, idempotent style |
| **GFM** | Inline formatting, strikethrough, autolinks, task lists, tables, and footnotes |
| **Math** | `$...$` and `$$...$$` as email-safe HTML — no images, SVG or Node |
| **Highlighting (optional)** | Inline-styled code highlighting through the `highlight` extra |
| **Designed by default** | White-minimal theme out of the box, with every token configurable in flat YAML frontmatter |
| **Email blocks** | `::: card` surfaces and `::: callout` notices in info, success, warning and error variants |
| **Data blocks** | `::: kpis` tiles, `::: steps` trackers and `::: rating` stars, theme-aware and email-safe |
| **Charts** | `::: chart` horizontal bars and `::: sparkline` trends, theme-aware and email-safe |
| **Safe** | Input is escaped; no raw HTML injection |
| **No Node.js** | MJML compilation handled by a Rust binding (mrml) |
| **comrak only** | Ships the compiled comrak parser wheel as the only parser; there is no Python fallback |

## Installation

```bash
pip install amail-md
```

Or with [uv](https://docs.astral.sh/uv/):

```bash
uv add amail-md
```

Requires Python 3.13+.

### Optional syntax highlighting

Code highlighting is an optional extra. It adds [Pygments](https://pygments.org/)
and keeps the output email-safe by emitting inline styles only:

```bash
pip install "amail-md[highlight]"
```

Or with uv:

```bash
uv add "amail-md[highlight]"
```

Without the extra, code blocks still render as plain `<pre><code>`; a
`CODE_HIGHLIGHT_UNAVAILABLE` warning is reported so you know highlighting was
skipped.

## comrak parser (the only parser)

The Markdown parsing stage uses the [comrak](https://github.com/kivikakk/comrak)
parser, exposed as a PyO3 extension and adopted in
[ADR-011](docs/adrs/011-comrak-pyo3-parser.md). It lives in
[`crates/comrak_parser`](crates/comrak_parser), is published as the
`amail-md-comrak` wheel and is imported as `amail_md_comrak`. It only parses;
the segmenter and linter stay in Python.

`amail-md-comrak` is a mandatory dependency, so a normal install builds or
fetches the compiled wheel and the pipeline uses it automatically. There is no
Python fallback and no parser-selection environment variable
([ADR-015](docs/adrs/015-single-comrak-parser.md)). If the native extension
cannot be imported, `get_parser()` raises `ParserUnavailableError` with install
and build instructions.

### Build the wheel locally

`uv sync` resolves the crate from
[`crates/comrak_parser`](crates/comrak_parser) and builds it with maturin. To
build it by hand instead:

```bash
uv venv --python 3.13
source .venv/bin/activate          # Windows: .venv\Scripts\activate
uv pip install maturin

cd crates/comrak_parser
maturin build --release --out dist
uv pip install dist/*.whl
```

On an activated virtualenv that already has the project installed,
`maturin develop --release` builds and installs the extension in one step.

### No parser selection

There is only one parser. `AMAIL_PARSER` is no longer read: setting it (to any
value, including `markdown-it`) is ignored and never changes or breaks the
pipeline. A missing native extension is a hard error:

```python
from amail_md.infrastructure.adapters.parser import (
    ParserUnavailableError,
    get_parser,
)

try:
    parser = get_parser()  # always ComrakParser
except ParserUnavailableError:
    ...  # install amail-md-comrak or build the wheel with Rust/maturin
```

On platforms without a prebuilt wheel, install a Rust toolchain and build the
crate (`uv sync` does this automatically from `crates/comrak_parser`).

## Quick Start

### From Python

```python
from amail_md import markdown_to_email

result = markdown_to_email("# Hello\n\nWorld")
print(result.html)
```

### From the CLI

```bash
echo "# Hello\n\nWorld" | amail-md
```

### With Theme

The default theme is white-minimal. Theme tokens are flat frontmatter keys and
every one is optional; override only what you need:

```python
from amail_md import markdown_to_email

md = """
---
font_size: 16px
line_height: 1.6
surface_color: "#FFFFFF"
content_padding: 32px
h1_size: 32px
accent_color: "#0F766E"
---

# Welcome

Your content here.
"""

result = markdown_to_email(md)
```

## Cards and Callouts

Group related content in a section-level surface with `::: card`, or draw
attention to a message with `::: callout`. Both are plain Markdown inside:

```markdown
::: card
### Order summary

| Item | Price |
|:-----|------:|
| Pro  | $12   |
:::

::: callout warning
Security check: never share this code with anyone.
:::
```

The card uses the theme `surface_color`, `border_color`, `content_radius` and
`content_padding`. The callout accepts an optional `info`, `success`, `warning`
or `error` variant (default `info`) and renders a tinted background with a 4px
left accent border. In the `text` part, a callout is prefixed with `[INFO]`,
`[SUCCESS]`, `[WARNING]` or `[ERROR]` and a blank line. Cards and callouts are
section-level, so they cannot contain another card, callout or `::: columns`.
See [Email Structure](docs/email-structure.md) for the full element reference.

## KPIs, Steps and Ratings

Show metrics, progress and a score without images or SVG:

```markdown
::: kpis
- Revenue: $12,400
- Customers: 1,240
- Churn: 2.1%
:::

::: steps
- [x] Account created
- [x] Identity verified
- [ ] Add a payment method
- [ ] Invite your team
:::

::: rating 4
:::
```

The `kpis` block builds a tile row from a `- Label: Value` list, `steps` derives
`done`/`current`/`pending` from a task list, and `rating` renders 1-5 Unicode
stars with an accessible `4 out of 5` label. All three are theme-aware, render
as `<mj-text>` tables (no images or SVG), and fall back to literal Markdown when
invalid. In the `text` part they render `Revenue: $12,400`, `[x]`/`[→]`/`[ ]`
steps and `★★★★☆ (4/5)`. See [Email Structure](docs/email-structure.md#kpis) for
the field list and limits.

## Charts and Sparklines

Compare values with horizontal bars or show a compact trend without images or
SVG:

```markdown
::: chart
- Groceries: 420
- Dining: 260
- Transport: 180
- Shopping: 340
:::

::: sparkline
- 12
- 18
- 15
- 22
- 28
:::
```

`chart` builds horizontal bars from a `- Label: Value` list, scaled to the
largest value; `sparkline` maps a numeric series to Unicode block glyphs scaled
between the minimum and maximum. Both are theme-aware, render as `<mj-text>`
tables/glyphs (no images or SVG), and fall back to a plain list when the body is
invalid. In the `text` part, a chart renders `Label: █████ Value` and a
sparkline renders the glyph run plus its `min–max` range. See
[Email Structure](docs/email-structure.md#chart) for the field list and limits.

## Format Markdown

Normalize a template to the canonical house style without changing its meaning.
Frontmatter and fenced-code content are preserved byte-for-byte.

```python
from amail_md import format_markdown

print(format_markdown("#   Title\n\n\nSome __bold__ and *italic* text.\n"))
# # Title
#
# Some **bold** and _italic_ text.
```

```bash
# Print canonical Markdown to stdout (default)
amail-md format email.md

# Rewrite in place, or check in CI (exit 1 if it would change)
amail-md format --write email.md
amail-md format --check email.md
```

## What You Get

The `markdown_to_email` function returns a `RenderResult`:

| Field | Type | Description |
|-------|------|-------------|
| `html` | `str` | Email-safe HTML (responsive, inline styles) |
| `text` | `str` | Rendered text/plain: 72-column prose, `text (URL)` links, tab-separated tables, flattened columns, numbered footnotes; frontmatter excluded (ADR-016) |
| `meta` | `dict` | Extracted metadata (subject, preheader...) |
| `warnings` | `list[str]?` | Optional lint and highlighting warnings |

The `text` part is derived from the same `EmailStructure` tree as the HTML, not
copied from the Markdown source: there is no YAML frontmatter, no `#`/`**`/`[]()`
syntax and no `:::` directives in it. From the CLI, `amail-md render --text
email.md` prints this rendered plaintext rather than the source.

## GFM Support

amail-md renders GitHub-Flavored Markdown end to end with the comrak parser:

- **Inline formatting** -- strong, emphasis, inline code, links, autolinks, and
  hard/soft line breaks, serialized to an email-safe HTML subset
  (`strong`, `em`, `del`, `code`, `a`, `br`). Arbitrary user HTML is escaped,
  never passed through.
- **Strikethrough** -- `~~text~~` renders as `<del>`.
- **Autolinks** -- bare URLs and `www.` links become links; email addresses use
  `mailto:`.
- **Task lists** -- `- [ ]` / `- [x]` render accessible text glyph checkboxes,
  never `<input>` or images.
- **GFM tables** -- header/separator syntax with per-column alignment, and
  inline formatting inside cells.
- **Footnotes** -- superscript references in the body plus an ordered footnote
  section at the end, with backlinks; numbered by first-reference order.
- **Code highlighting** (optional) -- via `pip install "amail-md[highlight]"`,
  with a fixed light theme and inline styles. Only allowlisted languages are
  highlighted; unsupported languages and a missing extra fall back to plain
  `<pre><code>` with a warning in `warnings`.

> **Not yet supported:** emoji shortcodes such as `:smile:` are rendered as
> literal text for now.

## Math

Math stays inside the email-safe HTML envelope:

````markdown
The area is $x^2$ and the ratio is $\frac{a}{b}$.
````

Math renders with `<sup>`/`<sub>`, Unicode and inline-table fractions. There is
no image, SVG, MathML, data URI, external asset or Node process. The `text/plain`
part degrades to readable forms such as `x²`, `a/b` and `√x`. See the
[Math guide](docs/math.md) for the supported TeX subset, delimiter rules and
fallbacks.

## How It Works

The library follows a **Ports & Adapters** (hexagonal) architecture. The pipeline is a sequence of pure functions, each feeding the next:

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Verify as verify_markdown()
    participant Email as markdown_to_email()
    participant Cfg as configurer
    participant Seg as segmenter engine
    participant Parse as MarkdownParser (Port)
    participant Lint as LinterEngine
    participant Render as renderer
    participant Compile as MjmlCompiler (Port)

    rect rgb(245, 248, 255)
    Note over User,Compile: Verify Flow
    User->>Verify: verify_markdown(source)
    Verify->>Seg: segment(source)
    Seg->>Parse: parse(source)
    Parse-->>Seg: GenericToken[]
    Seg-->>Verify: EmailStructure[]
    Verify->>Lint: validate(email_structure)
    Lint-->>Verify: errors[]
    Verify-->>User: errors[]
    end

    rect rgb(245, 255, 247)
    Note over User,Compile: Email Flow
    User->>Email: markdown_to_email(source)
    Email->>Cfg: configure(source)
    Cfg-->>Email: Frontmatter + Theme
    Email->>Seg: segment(source)
    Seg->>Parse: parse(source)
    Parse-->>Seg: GenericToken[]
    Seg-->>Email: EmailStructure[]
    Email->>Lint: validate(email_structure)
    Lint-->>Email: warnings[]
    Email->>Render: render(email_structure, theme)
    Render-->>Email: MJML
    Email->>Compile: compile(mjml)
    Compile-->>Email: HTML
    Email-->>User: RenderResult(html, text, meta, warnings)
    end
```

Each stage is independently testable. No I/O, no global state, no hidden dependencies.

### EmailStructure Model

The intermediate representation between parser and compiler:

| Type | Role |
|------|------|
| `Paragraph` | Plain text block (default fallback) |
| `Heading` | Section headers (h1-h6) |
| `Button` | Call-to-action with href, text, variant |
| `List` | Ordered or unordered list |
| `Quote` | Blockquote for cited content |
| `Image` | Responsive image with alt text and src |
| `Divider` | Horizontal rule / separator |
| `Spacer` | Vertical spacing element |
| `Columns` | Multi-column layout container |
| `ColumnCell` | One column within a Columns block |
| `Card` | Section-level surface grouping related blocks |
| `Callout` | Section-level tinted notice with a semantic variant |
| `Kpis` | KPI tile row from `- Label: Value` items |
| `Steps` | Progress tracker with done/current/pending items |
| `Rating` | 1-5 star rating |
| `Chart` | Horizontal bar chart from `- Label: Value` items |
| `Sparkline` | Compact trend from a numeric series |
| `Table` | GFM table with column alignment |
| `Code` | Code block with syntax highlighting |
| `MathBlock` | Display math (`$$...$$`) rendered as email-safe HTML |
| `Link` | Hyperlink to external resources |

## Configuration

Configuration is driven by YAML frontmatter embedded in the Markdown document.
Theme tokens are flat keys; every token is optional and falls back to the
white-minimal default:

```markdown
---
font_family: "Arial, sans-serif"
font_size: 16px
line_height: 1.6
surface_color: "#FFFFFF"
content_padding: 32px
accent_color: "#0F766E"
---

# Hello World

Your email content here.
```

Tokens cover colors, typography and layout: background/surface/text/muted/
heading/border/accent colors, the `h1_size`..`h6_size` scale, `content_width`,
`content_padding`, `content_radius`, `block_spacing`, `border_radius`,
`table_cell_padding` and `button_padding`. See the
[Theme v2 contract](docs/planning/contracts.md#theme-v2) for the full table,
defaults, rendering semantics and backward compatibility. No new dependency or
parser change is involved.

## Credits

Inspired by [emailmd](https://github.com/anypost/emailmd). We analyzed its
pipeline and chose a structured intermediate model over regex-based HTML
post-processing.

## Web playground and docs

The playground at <https://aros-team.github.io/amail_md/>,
the template gallery at <https://aros-team.github.io/amail_md/templates/> and
the docs at <https://aros-team.github.io/amail_md/docs/> ship as one static
GitHub Pages artifact. Node is a build-time tool only; the Python package never
imports it.

```bash
# Playground at http://localhost:5173/ (templates at /templates/)
cd web
npm install
npm run dev

# Or, from the repository root: build the playrun image and serve the
# playground against it in one command
task playrun

# Static production build into ../site/
npm run build

# Docs into ../site/docs/ (build the playground first)
cd ..
uv run --group docs zensical build --clean --strict
```

See [docs/hosting.md](docs/hosting.md) for the artifact layout, build order,
Cloud Run environment variables and the link check.

## Contributing

See the [Development Workflow](https://aros-team.github.io/amail_md/docs/contributing/development/) for the full process.

The project enforces a **Docs, Test, Implement** workflow:

1. Write documentation first
2. Write tests that verify the documentation
3. Implement to make tests pass

```bash
# Run the quality harness
uv run python scripts/harness.py

# Run tests
uv run pytest

# Lint and type check
uv run ruff check src/ tests/
uv run ty check src
```

## License

Apache License 2.0. See [LICENSE](LICENSE) for details.
