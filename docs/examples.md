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

## Custom Theme

```python
from amail_md import markdown_to_email

md = """
---
subject: Branded Email
theme:
  primary_color: "#1a73e8"
  secondary_color: "#ea4335"
  font_family: "Roboto, sans-serif"
  content_width: 600
---

# Branded Content

This email uses a custom theme.
"""

result = markdown_to_email(md)
```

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

## Math and Diagrams

Inline math uses `$...$`, display math uses `$$...$$`, and simple flowcharts use
a `mermaid` fence. Everything renders as email-safe HTML — text, `<sup>`,
`<sub>`, Unicode and tables — with no images, SVG, data URIs or Node. See
[Math and Diagrams](math-and-diagrams.md) for the supported subset.

````markdown
# Formula

The area is $x^2$ and the ratio is $\frac{a}{b}$.

$$
\sqrt{x + 1}
$$

```mermaid
flowchart LR
  A[Pedido] --> B{¿Pagado?}
  B -->|Sí| C[Enviar]
  B -->|No| D[Recordar]
```
````

Relevant fragments of the generated `html` (email wrapper trimmed):

```html
<p>The area is <span class="math" role="math" data-tex="x^2">x<sup>2</sup></span> and the ratio is <span class="math" role="math" data-tex="\frac{a}{b}"><table role="presentation" style="display:inline-table;vertical-align:middle;border-collapse:collapse"><tbody><tr><td style="border-bottom:1px solid #000;text-align:center">a</td></tr><tr><td style="text-align:center">b</td></tr></tbody></table></span>.</p>

<div class="math math-display" role="math" data-tex="\sqrt{x + 1}">√(x + 1)</div>

<table role="presentation" style="border-collapse:separate;border-spacing:6px">
  <tr>
    <td><!-- box: Pedido --></td>
    <td style="text-align:center">→</td>
    <td><!-- decision box: ◇ ¿Pagado? --></td>
  </tr>
  <tr>
    <td></td>
    <td style="text-align:center">Sí →</td>
    <td><!-- box: Enviar --></td>
  </tr>
  <tr>
    <td></td>
    <td style="text-align:center">No →</td>
    <td><!-- box: Recordar --></td>
  </tr>
</table>
```

The same document as `result["text"]`:

```text
Formula

The area is x² and the ratio is a/b.

√(x + 1)

Pedido → ¿Pagado?
¿Pagado? → Enviar (Sí)
¿Pagado? → Recordar (No)
```

Write `\$` for a literal dollar sign that must not open math, and read the
[Math and Diagrams](math-and-diagrams.md) guide for the full TeX/Mermaid
subset and invalid-input fallbacks.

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

