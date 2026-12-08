# Examples

## Simple Email

```python
from amail_md import markdown_to_email

md = """
---
subject: Welcome!
---

# Welcome to Our Service

Thanks for signing up. Here's what you need to know:

- **Step 1**: Verify your email
- **Step 2**: Complete your profile
- **Step 3**: Start creating

[Get Started](https://example.com/start)
"""

result = markdown_to_email(md)
```

## With Buttons

```markdown
---
subject: Launch Announcement
---

# We Just Launched!

Try our new product today.

[Learn More](https://example.com){.button}
```

## Multi-Column Layout

Two columns with `::: columns` and `::: column`. The `gap` attribute is
optional (`16px` by default); this example uses `24px`.

```markdown
---
accent_color: "#0F766E"
font_family: "Arial, sans-serif"
---

::: columns gap="24px"

::: column

### Left Side

Content for the left column.

:::

::: column

### Right Side

Content for the right column.

:::

:::
```

## Cards and Callouts

Section-level blocks group related content. A `card` uses the theme surface,
border and radius; a `callout` adds a semantic tint with a left accent border.

```markdown
---
accent_color: "#0F766E"
---

::: card
### Order summary

| Item | Price |
|:-----|------:|
| Pro  | $12   |

[View invoice](https://example.com/invoice){.button}
:::

::: callout warning
Security check: never share this code with anyone.
:::
```

The `text` part keeps the reading order: the card contributes only its children,
and the callout adds a label line plus a blank line.

```text
Order summary

Item	Price
Pro	$12

View invoice (https://example.com/invoice)

[WARNING]

Security check: never share this code with anyone.
```

The card uses `surface_color`, `border_color`, `content_radius` and
`content_padding`. The callout uses the variant palette (`info` blue, `success`
green, `warning` amber, `error` red), the theme `text_color`, a 4px left accent
border and `content_padding`. Both render as section-level `<mj-section>` nodes
and support the normal block Markdown surface. They cannot contain another
card, callout or `::: columns`, because MJML sections do not nest.

## Data Components

KPI tiles, step trackers and ratings are directives that render as email-safe
tables inside `<mj-text>`. They are theme-aware (accent, muted, border and table
background tokens) and never emit images or SVG.

```markdown
---
accent_color: "#0F766E"
---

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

The `kpis` block takes one `- Label: Value` list (split at the first `:`); the
`steps` block takes one task list and derives `done` (`[x]`), `current` (first
unchecked item) and `pending` (remaining unchecked items); the `rating` block
takes one integer `1..5` and an empty body, with its own `:::` closer. An invalid
body or value stays as literal Markdown instead of failing.

The same document as `result["text"]`:

```text
Revenue: $12,400
Customers: 1,240
Churn: 2.1%

[x] Account created
[x] Identity verified
[→] Add a payment method
[ ] Invite your team

★★★★☆ (4/5)
```

KPI values render at 28px in the theme `accent_color` over a
`table_header_background` tile, with the label in `muted_color`. Steps use `✓`,
`→` and `○` glyphs, with the current step in the accent. The rating uses filled
and empty stars in the accent and muted colours plus the visible `4 out of 5`
text. See [Email Structure](email-structure.md#kpis) for the full field list and
limits.

## Charts and Sparklines

Horizontal bar charts and compact trend lines render as email-safe HTML with no
images or SVG. Both are theme-aware and fall back to a plain list when invalid.

```markdown
---
accent_color: "#0F766E"
---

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

The `chart` block takes one `- Label: Value` list; each value must be a
non-negative number and each item splits at the first `:`. The `sparkline`
block takes one list of at least one numeric value. In HTML, `chart` renders
horizontal bars scaled to the series maximum (zero values are empty bars) and
`sparkline` renders Unicode block glyphs scaled between the series minimum and
maximum, with an accessible label listing the values and range.

The same document as `result["text"]`:

```text
Groceries: ██████████ 420
Dining: ██████ 260
Transport: ████ 180
Shopping: ████████ 340

▁▄▂▅█ 12–28
```

Bars are proportional to the maximum value; a zero value has no bar. With equal
sparkline values every glyph is the middle block `▄`. See
[Email Structure](email-structure.md#chart) for the field list and limits.

## Custom Theme

The default is white-minimal; a document overrides only the tokens it needs.
Theme tokens are flat frontmatter keys (not a nested `theme:` mapping), and every
token is optional:

```python
from amail_md import markdown_to_email

md = """
---
font_family: "Roboto, sans-serif"
font_size: 16px
line_height: 1.6
surface_color: "#FFFFFF"
content_padding: 32px
h1_size: 32px
accent_color: "#1a73e8"
content_width: 600
---

# Branded Content

This email keeps the white-minimal structure with a custom accent.
"""

result = markdown_to_email(md)
```

The full token list, defaults and rendering rules are in the
[Theme v2 contract](planning/contracts.md#theme-v2).

## With Plaintext Fallback

`markdown_to_email` returns both parts of a multipart email in one call. The
`text` value is real plaintext rendered from the email structure (ADR-016), not
a copy of the Markdown source: prose wraps at 72 columns, links become
`text (URL)`, tables are tab-separated and frontmatter is excluded.

```python
from amail_md import markdown_to_email

md = """
# Hello

Read the [guide](https://example.com/guide) before you start.

- First item
- Second item

[Get started](https://example.com/start)
"""

result = markdown_to_email(md)

# Use both in your email client
email_body = result["html"]
email_text = result["text"]
```

`result["text"]`:

```text
Hello

Read the guide (https://example.com/guide) before you start.

- First item
- Second item

Get started (https://example.com/start)
```

Render just the plaintext from the CLI:

```bash
amail-md render --text email.md
```

## GFM Email

GitHub-Flavored Markdown inline formatting, task lists, tables, footnotes and
optional syntax highlighting in a single document:

````markdown
# GFM Demo

This is **bold**, *italic*, ~~struck~~, and `inline code`.

https://example.com

- [x] Write the doc
- [ ] Run the tests

| Feature | Status |
|:--------|:------:|
| Tables  | **Done** |

A note here.[^1]

```python
print("hi")
```

[^1]: The footnote text.
````

```python
from amail_md import markdown_to_email

source = open("email.md").read()
result = markdown_to_email(source)
print(result["html"])
```

Relevant fragments of the generated `html` (email wrapper and inline styles
trimmed for readability):

```html
<h1>GFM Demo</h1>

<p>This is <strong>bold</strong>, <em>italic</em>, <del>struck</del>, and <code>inline code</code>.</p>

<a href="https://example.com">https://example.com</a>

<ul><li><span role="img" aria-label="Done">☑</span> Write the doc</li><li><span role="img" aria-label="Not done">☐</span> Run the tests</li></ul>

<table>
  <tr><th style="text-align:left">Feature</th><th style="text-align:center">Status</th></tr>
  <tr><td style="text-align:left">Tables</td><td style="text-align:center"><strong>Done</strong></td></tr>
</table>

<p>A note here.<sup><a href="#fn-1" id="fnref-1">1</a></sup></p>

<pre><code class="python"><span style="color: #008000">print</span>(<span style="color: #BA2121">"hi"</span>)
</code></pre>

<section class="footnotes"><h4>Footnotes</h4><ol><li id="fn-1"><p>The footnote text.</p> <a href="#fnref-1" aria-label="Back to reference 1">↩</a></li></ol></section>
```

The same document as `result["text"]` (rendered plaintext, ADR-016; the table
cells are separated by literal tabs):

```text
GFM Demo

This is bold, italic, struck, and inline code.

https://example.com

- ☑ Write the doc
- ☐ Run the tests

Feature	Status
Tables	Done

A note here.[1]

    print("hi")

[1] The footnote text.
```

The same document from the CLI:

```bash
amail-md render email.md -o email.html
amail-md render --text email.md
```

Highlighting requires the optional extra; without it the code block renders as
plain `<pre><code>` and a warning is reported:

```bash
pip install "amail-md[highlight]"
```

## Math

Inline math uses `$...$` and display math uses `$$...$$`. Everything renders as
email-safe HTML — text, `<sup>`, `<sub>`, Unicode and tables — with no images,
SVG, data URIs or Node. See [Math](math.md) for the supported subset.

````markdown
# Formula

The area is $x^2$ and the ratio is $\frac{a}{b}$.

$$
\sqrt{x + 1}
$$
````

Relevant fragments of the generated `html` (email wrapper trimmed):

```html
<p>The area is <span class="math" role="math" data-tex="x^2">x<sup>2</sup></span> and the ratio is <span class="math" role="math" data-tex="\frac{a}{b}"><table role="presentation" style="display:inline-table;vertical-align:middle;border-collapse:collapse"><tbody><tr><td style="border-bottom:1px solid #000;text-align:center">a</td></tr><tr><td style="text-align:center">b</td></tr></tbody></table></span>.</p>

<div class="math math-display" role="math" data-tex="\sqrt{x + 1}">√(x + 1)</div>
```

The same document as `result["text"]`:

```text
Formula

The area is x² and the ratio is a/b.

√(x + 1)
```

Write `\$` for a literal dollar sign that must not open math, and read the
[Math](math.md) guide for the full TeX subset and invalid-input fallbacks.

## Format Markdown

Normalize a template to the canonical house style without changing its
meaning. Frontmatter and fenced-code content are preserved byte-for-byte.

```python
from amail_md import format_markdown

source = "#   Title\n\n\nSome __bold__ and *italic* text.\n"
print(format_markdown(source))
# # Title
#
# Some **bold** and _italic_ text.
```

From the CLI:

```bash
# Print the canonical Markdown to stdout (default)
amail-md format bienvenida.md

# Rewrite in place
amail-md format --write bienvenida.md

# Check in CI: exit 1 if the file would change
amail-md format --check bienvenida.md
```

