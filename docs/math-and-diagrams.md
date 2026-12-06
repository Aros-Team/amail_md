# Math and Diagrams

amail-md renders math and simple flow diagrams as **email-safe HTML**: `<sup>`,
`<sub>`, Unicode characters and nested tables with inline styles. No image, SVG,
MathML, data URI, external asset, stylesheet, script or Node process is used, so
the output survives image blocking, dark mode and text-only clients.

For the full decision and exact markup contract, see
[ADR-017](adrs/017-math-and-diagrams.md) and
[the contracts](../planning/contracts.md). This page is the practical guide.

## Inline math

Wrap an expression in single dollar signs:

```markdown
The area is $x^2$ and the ratio is $\frac{a}{b}$.
```

- `$...$` is inline math.
- `\$` is a literal dollar sign and never opens math.
- `\(...\)` and `\[...\]` are **not** supported and stay literal text.

The opening `$` must be followed by a non-space character, the closing `$` must
be preceded by a non-space character and must not be immediately followed by a
digit, and the pair must be on one line. A `$` that does not satisfy these rules
is literal prose, so `Cost is $5.` and `$5 and $10` are not treated as math.

Inline math becomes a `<span>` that keeps the source expression in `data-tex`:

```html
<span class="math" role="math" data-tex="x^2">x<sup>2</sup></span>
```

`data-tex` is what the `text/plain` part uses to recover readable math (`x²`).

## Display math

Put `$$` on its own line, or put the whole block on one line:

```markdown
$$
\frac{a}{b}
$$
```

A paragraph becomes a display block (the `MathBlock` element) only when its whole
content is a `$$...$$` sequence. A `$$` that shares a paragraph with other text
is literal text. Display math renders in a block wrapper:

```html
<div class="math math-display" role="math" data-tex="\frac{a}{b}">…</div>
```

## Supported TeX

Only this subset is supported. Anything else is rendered literally; see
[Limitations](#limitations).

| Feature | Syntax | Example | HTML |
|---|---|---|---|
| Superscript (one character) | `x^2` | `$x^2$` | `x<sup>2</sup>` |
| Superscript (group) | `x^{2n}` | `$x^{2n}$` | `x<sup>2n</sup>` |
| Subscript (one character) | `x_i` | `$x_i$` | `x<sub>i</sub>` |
| Subscript (group) | `x_{i+1}` | `$x_{i+1}$` | `x<sub>i+1</sub>` |
| Fraction | `\frac{a}{b}` | `$\frac{a}{b}$` | numerator over denominator |
| Square root | `\sqrt{x}` | `$\sqrt{x+1}$` | `√` + overline span |
| Literal text | `\text{...}` | `$\text{per second}$` | `per second` |
| Greek letters | `\alpha` … | `$\alpha + \beta$` | `α + β` |
| Operators | `\times \pm \le \ge \ne \infty` | `$a \ne b$` | `a ≠ b` |
| Arrows | `\to \rightarrow \leftarrow \leftrightarrow \Rightarrow \Leftarrow \uparrow \downarrow` | `$x \to y$` | `x → y` |

Accepted aliases: `\leq` = `\le`, `\geq` = `\ge`, `\neq` = `\ne`.

Supported Greek letters:

- lowercase: `\alpha \beta \gamma \delta \epsilon \varepsilon \zeta \eta \theta
  \vartheta \iota \kappa \lambda \mu \nu \xi \pi \varpi \rho \varrho \sigma
  \varsigma \tau \upsilon \phi \varphi \chi \psi \omega`
- uppercase: `\Gamma \Delta \Theta \Lambda \Xi \Pi \Sigma \Upsilon \Phi \Psi
  \Omega`

Fractions use a small inline table with a real border between numerator and
denominator:

```html
<span class="math" role="math" data-tex="\frac{a}{b}"><table role="presentation" style="display:inline-table;vertical-align:middle;border-collapse:collapse"><tbody><tr><td style="border-bottom:1px solid #000;text-align:center;padding:0 3px">a</td></tr><tr><td style="text-align:center;padding:0 3px">b</td></tr></tbody></table></span>
```

Square roots use the Unicode `√` followed by an inline overline span around the
rendered radicand: `√<span style="text-decoration:overline">x</span>`. The
radicand is never parenthesized in HTML; parentheses are only used by the
plaintext renderer (`√x`, `√(x+1)`).

## Diagrams

A diagram is a fenced code block whose language is `mermaid`:

````markdown
```mermaid
flowchart TD
  A[Inicio] --> B{¿Válido?}
  B -->|Sí| C[Enviar]
  B -->|No| D[Corregir]
```
````

Supported grammar:

- **Direction:** `flowchart TD` (top-to-bottom) or `flowchart LR`
  (left-to-right) on the first non-empty line.
- **Process node:** `A[Texto]`.
- **Decision node:** `A{¿Sí o no?}`.
- **Arrow:** `A --> B`.
- **Plain connector:** `A --- B`.
- **Edge label:** `A -->|Sí| B` (also works on `---`).
- **References:** a node may be declared on its own line or inline in an edge;
  a bare id that is never declared uses the id as its label.

Diagrams render as a `role="presentation"` table grid. Boxes are table cells
with inline borders, arrows are `→`/`↓` glyphs, and decision labels are prefixed
with `◇`. Node ids are never shown; only labels are visible:

```html
<table role="presentation" style="border-collapse:separate;border-spacing:6px">
  <tr><td><!-- box: Inicio --></td></tr>
  <tr><td style="text-align:center">↓</td></tr>
  <tr><td><!-- decision box: ◇ ¿Válido? --></td></tr>
  <tr><td style="text-align:center">Sí →</td><td><!-- box: Enviar --></td></tr>
  <tr><td style="text-align:center">No →</td><td><!-- box: Corregir --></td></tr>
</table>
```

The exact cell layout depends on `TD` or `LR`, but every diagram is tables and
text: no images, SVG or scripts.

**Layout.** When the graph is a tree (one root, each other node exactly one
incoming edge, no cycle), `TD` groups nodes into rows and `LR` into columns, and
a branching decision puts its branches side by side. Cycles, merges (a node with
two incoming edges) and multiple roots render a deterministic edge-list table
with one row per edge. Both layouts are pure HTML tables and text; an invalid
diagram never produces a broken partial drawing, it falls back to a code block.

## Examples

### Math in a sentence

Markdown:

```markdown
If $x^2 + y^2 = r^2$, the radius is $\sqrt{x^2 + y^2}$.
```

Expected HTML (trimmed):

```html
<p>If <span class="math" role="math" data-tex="x^2 + y^2 = r^2">x<sup>2</sup> + y<sup>2</sup> = r<sup>2</sup></span>, the radius is <span class="math" role="math" data-tex="\sqrt{x^2 + y^2}">√<span style="text-decoration:overline">x<sup>2</sup> + y<sup>2</sup></span></span>.</p>
```

Plaintext:

```text
If x² + y² = r², the radius is √(x² + y²).
```

### Display fraction

Markdown:

```markdown
$$
\frac{a + b}{c}
$$
```

Expected HTML (trimmed):

```html
<div class="math math-display" role="math" data-tex="\frac{a + b}{c}">
  <table role="presentation" style="display:inline-table;vertical-align:middle;border-collapse:collapse">
    <tbody>
      <tr><td style="border-bottom:1px solid #000;text-align:center">a + b</td></tr>
      <tr><td style="text-align:center">c</td></tr>
    </tbody>
  </table>
</div>
```

Plaintext:

```text
(a + b)/c
```

### Flowchart

Markdown:

````markdown
```mermaid
flowchart LR
  A[Pedido] --> B{¿Pagado?}
  B -->|Sí| C[Enviar]
  B -->|No| D[Recordar]
```
````

Expected HTML shape: a `role="presentation"` table with four boxes and labelled
arrow glyphs (`Sí →`, `No →`). No `<img>` or `<svg>`.

Plaintext:

```text
Pedido → ¿Pagado?
¿Pagado? → Enviar (Sí)
¿Pagado? → Recordar (No)
```

## Escaping a dollar sign

Write `\$` whenever you need a literal dollar sign that must not open math:

```markdown
The price is \$5 and the identifier is \$HOME.
```

Renders as `The price is $5 and the identifier is $HOME.`

Because `$5` is already literal by the delimiter rules (no valid closing `$`),
the escape matters mainly for pairs such as `\$5\$` or text that would otherwise
look like math.

## Invalid input

- **Unknown TeX command:** rendered literally, without crashing. `$\sum x$`
  shows `\sum x`.
- **Broken TeX** (for example unbalanced braces): the whole expression is shown
  as escaped source inside the math wrapper.
- **Empty `$$` block:** stays literal text.
- **Invalid Mermaid:** the whole fence falls back to a plain code block with the
  original source, no highlighting and no warning. This includes subgraphs,
  `classDef`, styles, unsupported arrows and unsupported node shapes.

No math or diagram problem produces a lint warning.

## Limitations

- **Math:** no matrices, integrals, sums, products, aligned equations,
  multi-line environments, macros, `\left`/`\right` or commands outside the
  table above.
- **Diagrams:** no subgraphs, `classDef`/`style`/`click`, dotted or thick
  arrows, shapes other than `[...]` and `{...}`, comments or multiple diagrams
  in one fence.
- **Layout:** diagrams are approximate and readable, not pixel-perfect Mermaid
  layouts. Fractions depend on nested tables, and a few clients render borders
  slightly differently.
- **No images, SVG or assets:** by design. Nothing in this feature produces an
  `<img>`, `<svg>`, `<math>`, data URI, external URL, `<style>` block, script or
  web font. The output is pure HTML text and tables.
