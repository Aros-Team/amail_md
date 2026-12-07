# ADR-017: Render math and simple diagrams as email-safe HTML, without images

## Status

Accepted. The **diagram** parts of this ADR are superseded by
[ADR-018](018-remove-diagrams.md); the **math** parts remain in force.

> **Superseded by ADR-018.** The Mermaid diagram subsystem described below (the
> `Diagram` element, ```` ```mermaid ```` fences, diagram HTML and diagram
> plaintext) was removed. A ```` ```mermaid ```` fence is now an ordinary code
> block. The history is kept as written; only the diagram-related sections are
> affected.

## Date

2026-12-05

## Context

US-019 asks for an email that can include mathematical expressions and simple
flow diagrams that render in every mail client, with no bucket, no data URI, no
SVG and no Node runtime. The rendering target is hostile:

- Most clients block remote images by default and show an alt placeholder, so a
  PNG/JPEG fallback for every formula or diagram is invisible until the reader
  opts in.
- Gmail strips `data:` URIs from `img src`; Outlook desktop does not render SVG.
- MathML is not supported by Gmail (web/Android/iOS) or Outlook desktop.
- KaTeX and MathJax depend on JavaScript, a `<style>` block and web fonts, all
  of which mail clients strip or cannot load.
- Mermaid's own CLI requires Node and produces SVG.
- `position`, `flex`, `grid`, `@media`, external stylesheets and web fonts are
  unreliable. The safe baseline is nested tables, `role="presentation"`, inline
  styles, text and Unicode.

The library already renders email from a typed `EmailStructure` tree and derives
`text/plain` from that same tree (ADR-016). Math and diagrams must join that
pipeline instead of bolting a second renderer onto the HTML.

## Decision

Math and simple flow diagrams are **source-level Markdown constructs** that the
single comrak parser (ADR-015) exposes as ordinary inline/fence tokens and that
the segmenter turns into two new email structure elements:

| Source | Element | Fields |
|---|---|---|
| Inline `$...$` inside a paragraph or heading | inline HTML inside `Paragraph.text` / `Heading.text` | — |
| Display `$$...$$` alone in a paragraph | `MathBlock` | `tex: str` |
| ```` ```mermaid ```` fence | `Diagram` | `source: str` |

> **Superseded by ADR-018:** the `Diagram` row is no longer part of the model.
> A ```` ```mermaid ```` fence is now an ordinary `Code` block.

Every rendered byte is **email-safe HTML**: `<sup>`/`<sub>`, Unicode
characters, and nested `<table>` cells with inline styles. No image, SVG,
MathML, data URI, external asset, stylesheet, script, Node process or browser is
used at render time or at runtime.

### 1. Math syntax

- **Inline math** opens with `$` and closes with `$`: `$x^2$`.
- **Display math** is a paragraph containing only `$$...$$`, on one line
  (`$$x^2$$`) or across lines:

  ```markdown
  $$
  \frac{a}{b}
  $$
  ```

- `\$` is an escaped dollar sign and is never a delimiter. It renders as a
  literal `$`.
- `\(...\)` and `\[...\]` are **not** supported; they stay literal text.
- Math is recognized in `text` content only. It is never recognized inside
  inline code, code fences, links' URLs or raw HTML, which keep their normal
  behavior.

#### Inline delimiter rules

A `$` pair is inline math only when all of these hold:

1. the opening `$` is not escaped (`\$`) and is immediately followed by a
   non-whitespace character other than `$`;
2. the closing `$` is immediately preceded by a non-whitespace character and is
   not escaped;
3. the closing `$` is not immediately followed by a digit (currency guard);
4. the pair is on one source line.

Any `$` that does not satisfy these rules is literal text. This makes
`Cost is $5.`, `$5 and $10` and `x$y` literal prose, while `$x^2$` and
`$a+b$` are math. `\$5` is always the literal text `$5`.

#### Display block detection

comrak emits the `$$` / content / `$$` lines of a display block as a single
`inline` token inside one paragraph token. A paragraph becomes a `MathBlock`
when its trimmed inline content consists **only** of a `$$`-delimited
sequence. A `$$` sequence that shares a paragraph with other text is literal
text, not math. An empty display block (`$$` followed immediately by `$$`) is
not recognized and stays literal.

#### Supported TeX subset

The parser supports the following constructs and nothing else. Whitespace
between tokens is insignificant; `\text{...}` preserves its content verbatim.

| Construct | Syntax | Example | HTML rendering |
|---|---|---|---|
| Superscript, one token | `x^2` | `$x^2$` | `x<sup>2</sup>` |
| Superscript, group | `x^{2n}` | `$x^{2n}$` | `x<sup>2n</sup>` |
| Subscript, one token | `x_i` | `$x_i$` | `x<sub>i</sub>` |
| Subscript, group | `x_{i+1}` | `$x_{i+1}$` | `x<sub>i+1</sub>` |
| Fraction | `\frac{a}{b}` | `$\frac{a}{b}$` | nested inline-table, numerator over denominator |
| Square root | `\sqrt{x}` | `$\sqrt{x+1}$` | `√` followed by an overline span around the rendered radicand |
| Text | `\text{...}` | `$\text{per second}$` | escaped literal text |
| Greek, lowercase | `\alpha` … | `$\alpha$` | `α` |
| Greek, uppercase | `\Gamma` … | `$\Sigma$` | `Γ` … `Σ` |
| Operators | `\times \pm \le \ge \ne \infty` | `$a \pm b$` | `× ± ≤ ≥ ≠ ∞` |
| Arrows | `\to \rightarrow \leftarrow \leftrightarrow \Rightarrow \Leftarrow \uparrow \downarrow` | `$x \to y$` | `→ ← ↔ ⇒ ⇐ ↑ ↓` |

Aliases: `\leq` = `\le`, `\geq` = `\ge`, `\neq` = `\ne`.

Exact Greek set:

- lowercase: `\alpha \beta \gamma \delta \epsilon \varepsilon \zeta \eta \theta
  \vartheta \iota \kappa \lambda \mu \nu \xi \pi \varpi \rho \varrho \sigma
  \varsigma \tau \upsilon \phi \varphi \chi \psi \omega`
- uppercase: `\Gamma \Delta \Theta \Lambda \Xi \Pi \Sigma \Upsilon \Phi \Psi
  \Omega`

**Not supported, by decision:** matrices, `\begin{...}`/`\end{...}`,
integrals, sums, products, aligned equations, multi-line environments, macros,
`\left`/`\right`, and any command not listed above. Unsupported commands render
literally as described under *Invalid input*.

#### Inline math HTML contract

Inline math is a wrapper `<span>` with the source TeX in `data-tex` and the
rendered content inside:

```html
<span class="math" role="math" data-tex="x^2">x<sup>2</sup></span>
```

- `class="math"` and `data-tex` are required on every inline math span.
- `role="math"` is emitted for assistive technology and is harmless in clients
  that ignore ARIA.
- `data-tex` contains the exact authored TeX, HTML-escaped (`&`, `<`, `>`, `"`,
  `'`). It is what the plaintext renderer uses to recover readable math; it is
  not user-visible.
- The inner content is generated only from the supported subset. It never
  contains an `<img>`, `<svg>`, `<math>`, `<style>`, `<script>` or external
  reference.
- Only inline styles are emitted. No CSS class other than `math` is required for
  rendering; styling lives in `style` attributes on the inner elements.

Canonical shapes:

```html
<!-- x^2 -->
<span class="math" role="math" data-tex="x^2">x<sup>2</sup></span>

<!-- x_i -->
<span class="math" role="math" data-tex="x_i">x<sub>i</sub></span>

<!-- \frac{a}{b} (styles illustrative; the border must be inline) -->
<span class="math" role="math" data-tex="\frac{a}{b}"><table role="presentation" style="display:inline-table;vertical-align:middle;border-collapse:collapse;margin:0 1px"><tbody><tr><td style="border-bottom:1px solid #000;text-align:center;padding:0 3px">a</td></tr><tr><td style="text-align:center;padding:0 3px">b</td></tr></tbody></table></span>

<!-- \sqrt{x+1} -->
<span class="math" role="math" data-tex="\sqrt{x+1}">√<span style="text-decoration:overline">x+1</span></span>
```

`MathBlock` wraps the same rendered content in a display wrapper:

```html
<div class="math math-display" role="math" data-tex="\frac{a}{b}">…</div>
```

The exact `style` values may follow the email theme, but the structural tags and
attributes above are the contract.

### 2. Diagram syntax

> **Superseded by [ADR-018](018-remove-diagrams.md):** diagrams were removed.
> Everything in this section is historical; a ```` ```mermaid ```` fence is now
> an ordinary code block.

A diagram is a fenced code block whose info string is `mermaid`:

````markdown
```mermaid
flowchart TD
  A[Inicio] --> B{¿Válido?}
  B -->|Sí| C[Enviar]
  B -->|No| D[Corregir]
```
````

Supported grammar:

- **Header:** the first non-empty line is `flowchart TD` or `flowchart LR`.
  `TD` flows top-to-bottom, `LR` left-to-right. No other header is accepted.
- **Node declaration:** `ID[Label]` for a process box, `ID{Label}` for a
  decision box. `ID` matches `[A-Za-z][A-Za-z0-9_]*`. The label is free text on
  one line.
- **Edges:** `A --> B` (arrow) or `A --- B` (plain connector). Edges may be
  written on their own line or inline with node declarations.
- **Edge labels:** `A -->|Sí| B` or `A ---|texto| B`. The label sits between
  pipes on the connector.
- A node referenced only by its id and never declared takes the id as its label.
- Nodes may be declared on their own line or inline in an edge.
- Linear chains and simple branches are supported.

#### Layout policy

The renderer chooses one of two email-safe table layouts, both deterministic:

- **Tree layout.** When the graph has exactly one root, every other node has
  exactly one incoming edge and there is no cycle, nodes are grouped by their
  distance from the root. `flowchart TD` renders those groups as rows and
  `flowchart LR` renders them as columns. A branching node (a decision with two
  or more outgoing edges) puts its branches side by side, so the branch reads as
  a grid instead of a stack.
- **Edge-list fallback.** Cycles, merges (a node with more than one incoming
  edge) and multiple roots cannot be laid out as a tree. They render as a
  deterministic edge-list table with one row per edge in source order, plus a
  row per isolated node. This is still HTML tables and text; it never raises and
  never degrades to an image.

**Not supported, by decision:** subgraphs, `classDef`/`class`/`style`, `click`,
comments, dotted/thick/bidirectional links, shapes other than `[]` and `{}`,
direction changes mid-flow, multiple diagrams in one fence and HTML labels. Any
line outside this grammar makes the whole fence fall back to plain code.

#### Diagram HTML contract

The diagram is a nested **table grid** with `role="presentation"` and inline
styles only:

- `flowchart TD`: a table whose rows are steps; node boxes are `td` cells with a
  nested table (border, padding), and arrows are cells containing `↓`.
- `flowchart LR`: a table whose columns are steps; arrows are cells containing
  `→`.
- Decision nodes render as a bordered box whose label is prefixed with `◇`; a
  true diamond is not achievable without CSS transforms, so this is a
  deliberate, email-safe approximation.
- Edge labels render next to the arrow glyph, for example a cell containing
  `Sí →`.
- Node ids are never shown; only labels are visible.
- No `<img>`, `<svg>`, `<math>`, `<style>`, `<script>`, `data:` URI, external
  font or CSS `url()` is emitted. `role="presentation"` keeps the layout table
  out of the accessibility tree; the `text/plain` part is the accessible
  alternative.

### 3. Email-client limitations

- Images and SVG are out of scope, so image blocking and SVG stripping cannot
  break the output. Math and diagrams are text/tables and survive image blocking,
  dark mode and text-only clients.
- Gmail strips `<style>` blocks and external stylesheets; only inline styles are
  emitted.
- Nested `display:inline-table` with `vertical-align:middle` is the portable way
  to draw a fraction. `flex`, `grid`, `position` and CSS transforms are not used.
- Outlook desktop has weak support for `border-radius` and `text-decoration`;
  the contract never relies on them for meaning. A fraction uses a real border
  on a table cell, not an underline.
- Complex math remains readable but is not typeset to print quality. This is a
  deliberate trade-off for universal rendering.
- Diagrams are approximate: boxes and arrow glyphs communicate flow, not exact
  Mermaid layouts. Branch labels are textual.

### 4. Invalid input and fallbacks

**TeX:**

- Unknown command: the command is emitted literally (HTML-escaped), and parsing
  continues with the following tokens. `$\sum x$` shows `\sum x`, with no crash
  and no lint warning.
- Unbalanced braces or any other structural error: the whole expression renders
  as escaped literal source inside the `span`/`div` wrapper, and `data-tex` is
  preserved. No exception escapes.
- Empty display block: stays literal text.
- Math problems are never parse errors and never produce warnings; they degrade
  to readable text.

**Mermaid:**

- Any syntax error or unsupported construct makes the **whole** fence render as
  a plain `Code` block with the original source, `language` cleared so no
  highlighting is attempted, and **no warning**. Content is preserved and the
  reader sees the source rather than a broken drawing.
- A `mermaid` fence inside another fence is ordinary code.

### 5. Plaintext degradation

`markdown_to_email(...)["text"]` (ADR-016) renders math and diagrams from the
same elements, not from HTML:

- Inline math is recovered from `data-tex` (or `MathBlock.tex`) with a
  math-to-text renderer. This is why `data-tex` exists.
- Superscripts/subscripts use Unicode when every character has a mapping
  (`x²`, `x₁`); otherwise they use `^(...)` and `_(...)`.
- Fractions render `a/b`, with parentheses around compound sides:
  `(a+1)/(b-1)`.
- Square roots render `√x`, or `√(x+1)` for a compound radicand.
- Greek letters and operators render their Unicode characters (`α`, `×`, `±`,
  `≤`, `≥`, `≠`, `∞`, `→`, ...).
- `\text{...}` renders its content verbatim.
- Display math is its own plaintext block, joined like any other block.
- A diagram renders one line per edge in source order:
  `From → To` or `From — To`, with ` (label)` appended when the edge is
  labelled. A node with no edges renders its label on its own line.
- Plaintext never contains HTML tags, `$`, `$$`, `\command` or Mermaid syntax.

## Consequences

> **Superseded by ADR-018:** the diagram consequences below are historical. The
> math consequences remain in force.

Positive:

- Math and diagrams survive image blocking, SVG stripping, dark mode and
  text-only clients because they are text and tables.
- No bucket, data URI, external asset, Node process or browser is involved, so
  the library keeps its "no Node.js" and deterministic-output promises.
- Math reuses the existing inline model (`Paragraph.text` / `Heading.text`) and
  the existing element/MJML/plaintext registries, so it does not add a parallel
  rendering path.
- The strict supported subset is testable and predictable. Unsupported input
  degrades to readable literal text instead of crashing or producing broken
  markup.
- `data-tex` preserves the source expression, so the `text/plain` part can
  render readable math without re-parsing HTML.

Negative / trade-offs:

- Only a small TeX subset is supported; matrices, integrals, sums and aligned
  equations are impossible by design.
- Diagrams are approximate: no subgraphs, styles or exact Mermaid layout.
- Fractions and diagrams depend on nested tables and inline styles; readability
  varies slightly between clients, even though structure survives everywhere.
- The inline serializer and the plaintext flattener must both learn the math
  wrapper, so the inline contract grows.
- Unsupported Mermaid silently falls back to code, so the author must notice the
  loss of the diagram without a warning. This is intentional to keep warnings
  meaningful.

## Alternatives considered

- **Render formulas/diagrams to PNG/JPEG and embed or link them.** Rejected:
  most clients block images by default, the output becomes invisible and
  non-searchable, and hosting requires a bucket or base64 (stripped by Gmail).
- **Render to SVG.** Rejected: Outlook desktop and several clients do not render
  SVG, and Gmail strips it in many contexts.
- **Use MathML.** Rejected: Gmail and Outlook do not support it, and fallback
  markup is not portable.
- **Use KaTeX/MathJax or Mermaid CLI.** Rejected: they need JavaScript, a
  `<style>` block, web fonts or Node, all outside the email-safe runtime and the
  project's no-Node guarantee.
- **Keep math/diagrams out of scope.** Rejected: US-019 explicitly asks for
  them, and the workaround (pre-rendered images) is worse for deliverability.
- **Support the full TeX/Mermaid languages with a best-effort renderer.**
  Rejected: it multiplies the failure modes and makes the output unpredictable.
  A small, strict subset with literal fallback is safer for email.

## Links

- Story: `US-019` — Diagramas y fórmulas como HTML, sin imágenes.
- Related: ADR-012 (inline HTML model), ADR-014 (`:::` containers),
  ADR-015 (comrak is the only parser), ADR-016 (plaintext policy).
- User guide: [`docs/math.md`](../math.md).
- Contract: [`docs/planning/contracts.md`](../planning/contracts.md).
- Element reference: [`docs/email-structure.md`](../email-structure.md).
