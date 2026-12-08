# Contracts — amail-md

## Public Python API (library contract)

### `verify_markdown(source: str) -> list[ValidationError]`

- **Input:** Markdown source string (may include YAML frontmatter in future).
- **Output:** list of `ValidationError` (empty means no findings).
- **Error model:** `ValidationError` has `line`, `column`, `code`, `message`,
  `suggestion`, `severity` (`"error" | "warning"`).
- **Current behavior:** the source is parsed and segmented into
  `EmailStructure` elements, then the linter engine runs every rule registered
  in `ACTIVE_RULES`. Rules operate on the typed structure, not on raw markdown.

#### Linter error codes

Severity meaning: `error` = the email will not render correctly and must be
fixed; `warning` = the email may render incorrectly or degrade in some clients
and should be fixed.

| Code | Severity | Condition |
|------|----------|-----------|
| `BUTTON_MISSING_HREF` | error | `Button.href` is empty or whitespace. |
| `BUTTON_MISSING_TEXT` | error | `Button.text` is empty or whitespace. |
| `IMAGE_MISSING_SRC` | error | `Image.src` is empty or whitespace. |
| `HEADING_INVALID_LEVEL` | error | `Heading.level` is outside `1..6`. |
| `LINK_EMPTY_TEXT` | error | `Link.text` is empty or whitespace. |
| `TABLE_EMPTY` | warning | `Table` has no headers and no rows. |
| `CODE_BLOCK_UNSUPPORTED` | warning | `Code.language` is set and not supported. |
| `BUTTON_TEXT_LONG` | warning | `Button.text` is longer than 40 characters. |
| `HEADING_EMPTY` | warning | `Heading.text` is empty or whitespace. |
| `PARAGRAPH_EMPTY` | warning | `Paragraph.text` is empty or whitespace. |
| `LINK_RELATIVE_URL` | warning | `Link.href` is relative (no absolute scheme). |
| `BUTTON_RELATIVE_URL` | warning | `Button.href` is relative (no absolute scheme). |
| `IMAGE_RELATIVE_URL` | warning | `Image.src` is relative (no absolute scheme). |
| `IMAGE_MISSING_ALT` | warning | `Image.alt` is empty or whitespace. |

Thresholds:

- **Empty checks** use `str.strip()`; whitespace-only content counts as empty.
- **Heading levels** must be integers in the inclusive range `1..6`.
- **Button text length** is measured in characters; a text of exactly 40
  characters is valid, 41 or more produces `BUTTON_TEXT_LONG`.
- **Supported code languages** (case-insensitive): the canonical allowlist in
  [Code highlighting policy](#code-highlighting-policy). `text` and `plaintext`
  are not highlight languages. An unset `Code.language` is not a finding.
- **Table empty** means both `headers` and `rows` are empty; a table with only
  headers or only rows is not reported.
- **Relative URLs** allow the schemes `http://`, `https://`, `mailto:`, and
  `tel:`; empty URLs are handled by the missing-field rules, not by the
  relative-URL rules.

### `markdown_to_email(source: str, config: dict | None = None, config_override: bool = False) -> dict[str, Any]`

- **Input:** Markdown source string (puede incluir frontmatter YAML para configuración de tema/renderizado).
- **Config:** `config` es un bloque de configuración (dict/YAML equivalente) con el mismo esquema que el frontmatter.
  - Si el documento **no** tiene frontmatter: se usa `config`.
  - Si el documento **sí** tiene frontmatter y `config_override=True`: `config` reemplaza el frontmatter.
  - Si el documento **sí** tiene frontmatter y `config_override=False`: se ignora `config` (se respeta el frontmatter).
- **Output:** dict con claves:
  - `html` (str): HTML seguro para email.
  - `text` (str): texto plano renderizado desde el `EmailStructure` (ADR-016), **no** la fuente original.
    Ver [Plaintext (`text`) contract](#plaintext-text-contract) para el formato exacto.
  - `meta` (dict): configuración de tema resuelta (incluye defaults cuando el documento no declara frontmatter).
  - `warnings` (list): hallazgos de lint/parseo; vacía cuando no hay hallazgos.
- **Frontmatter/config:** solo configuración del correo (tema/layout/estilos/componentes/variables de plantilla).
  No incluye metadata de envío como `subject`, `preheader`, destinatarios o headers.
- **Recursos:** se puede declarar `resources-origin` (opcional). Si existe, los recursos relativos se
  resuelven contra ese origen; las URLs absolutas externas siguen permitidas. La librería no aloja ni
  descarga assets, solo resuelve/aplica rutas.
- **Fuentes:** las fuentes pueden declararse como nombre (`"Arial, sans-serif"`) o como recurso/ruta
  (`fonts/worksans.woff2`, URL absoluta o relativa). Las rutas relativas se resuelven con `resources-origin`.
- **Defaults de estilo:** los encabezados (`h1`-`h6`) se renderizan en negrita por defecto.
- **Stability:** nombres de claves = contrato público; valores pueden enriquecerse.

## Theme v2

Theme v2 defines the white-minimal default styling for the rendered email and
the flat frontmatter (or `config` mapping) tokens that customize it. Every token
is optional and takes the default below when omitted. Tokens are declared
directly at the top level of the frontmatter, not inside a nested `theme:`
mapping. Unknown keys are ignored. This section is the target contract for
US-025; it does not involve a new dependency or a parser change, and no ADR was
created (user decision).

### Tokens and defaults

#### Colors

| Key | Default | Meaning |
|---|---|---|
| `background_color` | `#FFFFFF` | Email body background. |
| `surface_color` | `#FFFFFF` | Content card/section background; falls back to `background_color` when omitted. |
| `text_color` | `#111827` | Default body text. |
| `muted_color` | `#6B7280` | Secondary or de-emphasized copy. |
| `heading_color` | `#111827` | Heading text. |
| `border_color` | `#E5E7EB` | Card border, table borders and dividers. |
| `accent_color` | `#0F766E` | Links, buttons and quote accents. |
| `button_text_color` | `#FFFFFF` | Button label. |
| `table_header_background` | `#F9FAFB` | Table header row background. |
| `quote_background` | `#F9FAFB` | Callout/blockquote background. |
| `quote_border_color` | `#0F766E` | Callout/blockquote left border. |
| `code_background` | `#F3F4F6` | Inline code and code-block background. |

#### Typography

| Key | Default | Meaning |
|---|---|---|
| `font_size` | `17px` | Body font size. |
| `line_height` | `1.65` | Body line height (unitless multiplier). |
| `h1_size` | `30px` | Level-one heading size. |
| `h2_size` | `24px` | Level-two heading size. |
| `h3_size` | `20px` | Level-three heading size. |
| `h4_size` | `18px` | Level-four heading size. |
| `h5_size` | `17px` | Level-five heading size. |
| `h6_size` | `17px` | Level-six heading size. |
| `heading_line_height` | `1.25` | Shared line height for `h1`..`h6`. |
| `headings_bold` | `true` | Existing flag; headings stay bold by default. |

`font_family` and `h1_font_family`..`h6_font_family` remain part of the theme
contract from the section above. When a per-heading stack is omitted it falls
back to `font_family`.

#### Layout and spacing

| Key | Default | Meaning |
|---|---|---|
| `content_width` | `600px` | Maximum content width (existing key). |
| `content_padding` | `32px` | Inner padding of the content card (outer wrapper) and the callout section. |
| `card_padding` | `24px` | Inner padding of a `::: card` section. |
| `content_radius` | `12px` | Corner radius of the content card. |
| `block_spacing` | `24px` | Vertical rhythm between blocks and headings. |
| `border_radius` | `10px` | Corner radius for buttons, images and other boxed elements. |
| `table_cell_padding` | `12px 14px` | Table cell padding (CSS shorthand). |
| `button_padding` | `14px 24px` | Button inner padding (CSS shorthand). |

### Rendering semantics

- **Body and card:** the body uses `background_color`. All content is wrapped in
  a single card/section with `surface_color`, a `1px solid border_color` border,
  `content_radius` and `content_padding`.
- **Text:** body copy uses `font_size`, `line_height` and `text_color`; muted
  copy uses `muted_color`. Headings use `heading_color`, `heading_line_height`
  and the per-level sizes (`h1_size`..`h6_size`), with vertical rhythm from
  `block_spacing`. Headings remain bold by default.
- **Tables:** tables use `border_color`, `table_header_background`,
  `table_cell_padding`, the body `font_size`/`line_height` and a `600` header
  font weight. Per-column alignment from the GFM separator row is preserved.
- **Quotes:** blockquotes render as a callout with `quote_background` and a left
  border in `quote_border_color`. The `::: callout info` variant uses a neutral
  `#F8FAFC` background and the theme `accent_color` as its left border, while
  `success`, `warning` and `error` keep their semantic palettes.
- **Buttons:** buttons use `accent_color` as background, `button_text_color` as
  label color, and `button_padding` plus `border_radius`.
- **Dividers, images and code:** dividers use `border_color` at `1px`; images
  use `border_radius`; inline code and code blocks use `code_background`.
- **Links:** links use `accent_color`.

### Backward compatibility

- Existing keys keep working with their documented meaning: `font_family`,
  `h1_font_family`..`h6_font_family`, `background_color`, `text_color`,
  `accent_color`, `border_radius`, `content_width`, `headings_bold` and
  `resources-origin`.
- New keys are optional; a document that uses none of them renders with the
  white-minimal defaults above.
- `surface_color` falls back to `background_color` when omitted, so existing
  documents keep their current background on the content card.
- The default `border_radius` changes from `4px` to `10px`. This is a visual
  change on upgrade; set `border_radius: 4px` to keep the previous look.
- The theme-cohesion pass raises the default body scale to `17px`/`1.65`, sets
  `h1_size` to `30px`, introduces `card_padding: 24px` and widens
  `table_cell_padding` to `12px 14px`. These are visual changes on upgrade; set
  the previous values explicitly to keep the old look.
- The frontmatter exposes every token above. Unknown keys are ignored, as
  already specified for the config contract.

## Plaintext (`text`) contract

`markdown_to_email(...)["text"]` is rendered from the typed `EmailStructure`
elements produced by the segmenter, never from the source and never by stripping
tags from the HTML (ADR-016). Frontmatter is configuration only and is excluded;
only the body is rendered. The output is deterministic byte-for-byte: `\n` line
endings, no leading or trailing blank lines, exactly one trailing `\n`.

- **Prose** (headings, paragraphs, lists, quotes, images, buttons) wraps at
  **72 columns**. Long words and URLs are not broken. A hard break (`<br>`) or
  soft break collapses to a single space during wrapping.
- **Links and buttons** render as `text (URL)`; an autolink whose text already
  equals the URL renders as the URL once. A `mailto:` autolink whose text is
  the address also renders once, without the scheme.
- **Lists**: `- ` for unordered, `1. `, `2. `, ... for ordered, and `☑` / `☐`
  for checked / unchecked task items.
- **Quotes** prefix every line with `> `. **Dividers** render as `---`.
  **Spacers** add a blank line.
- **Tables** render header cells first, then rows, as cells joined by literal
  tabs on one line; no alignment row, no wrapping.
- **Code** is indented four spaces, without a fence, language label,
  highlighting or wrapping.
- **Columns** are flattened in reading (source) order, one blank line between
  columns.
- **Images** render `alt (src)`, or just `src` when `alt` is blank.
- **Footnotes**: references render `[n]` in the body and the notes are listed at
  the end as `[n] <note text>`, in number order.
- **Math**: inline and display math render from the source TeX as Unicode text:
  `x²`, `x₁` (or `x_i` when no Unicode form exists), `a/b`, `√x`, Greek letters
  and operators. See [Math](#math).
- The output never contains HTML tags, Markdown control syntax (`#`, `**`, `_`,
  backticks, `[text](url)`, pipes, `:::`, `$`, `$$` or `\command`) or
  frontmatter.

### Input → expected `text`

````markdown
---
accent_color: "#0F766E"
---

# Welcome

Read the [guide](https://example.com/guide) before you start, then check the
[FAQ](https://example.com/faq) for the details you need.

- First item
- Second item

> Ship small, ship often.

| Plan | Price |
|:-----|------:|
| Pro  | $12   |

```python
print("hi")
```

---

::: columns
::: column
Left column.
:::
::: column
Right column.
:::
:::

![Logo](https://example.com/logo.png)

A note.[^1]

[^1]: The footnote text.
````

Expected `text` (blank lines shown as blank; the table cells are separated by
literal tabs):

```text
Welcome

Read the guide (https://example.com/guide) before you start, then check
the FAQ (https://example.com/faq) for the details you need.

- First item
- Second item

> Ship small, ship often.

Plan	Price
Pro	$12

    print("hi")

---

Left column.

Right column.

Logo (https://example.com/logo.png)

A note.[1]

[1] The footnote text.
```

### `format_markdown(source: str) -> str`

- **Entrada:** Markdown de email (puede incluir frontmatter YAML).
- **Salida:** el mismo documento en Markdown canónico (estilo de la casa).
- **Motor:** block-aware sobre el Markdown crudo, no un round-trip de tokens del
  parser. El motor separa el frontmatter, agrupa el cuerpo en bloques tipados
  (fence, encabezado, tabla, lista, párrafo) y reemite cada bloque con una regla
  explícita. La normalización inline corre solo sobre texto que no es código.
  Reutiliza las mismas reglas canónicas que el pipeline de render, pero **no
  llama al parser** ni depende de la selección de parser, así que no añade
  dependencias nuevas.
- **Función pura:** misma entrada -> misma salida; sin I/O ni estado oculto.
- **No reescribe el significado:** solo normaliza espaciado y sintaxis inline.

#### Reglas de formato

Reglas estructurales (bloques):

| Regla | Resultado canónico |
|-------|--------------------|
| Espaciado entre bloques | exactamente una línea en blanco entre elementos de bloque |
| Líneas en blanco iniciales | eliminadas (el documento no empieza con líneas en blanco) |
| Final del archivo | exactamente un salto de línea final |
| Encabezados ATX | `#` con un solo espacio tras el nivel y sin hashes de cierre |
| Listas con viñetas | `-` como marcador; anidación con 2 espacios |
| Listas ordenadas | renumeradas secuencialmente (`1.`, `2.`, ...) |
| Tablas | celdas rellenadas al ancho de columna; separadores con `>= 3` guiones; alineación preservada |
| Atributos `{.attrs}` | en la línea del elemento, separados por espacios |
| Frontmatter YAML | preservado byte a byte, incluidos los delimitadores |
| Code fences | el contenido del bloque cercado se preserva byte a byte |

Reglas inline:

| Regla | Resultado canónico |
|-------|--------------------|
| Énfasis fuerte | `**bold**` |
| Énfasis | `_italic_` |
| Enlaces | `[text](url)` sin espacios internos |
| Código inline | backticks mínimos necesarios para el contenido |
| Prosa | sin reajuste de línea (no hard wrapping) |

#### Garantías

- **Idempotencia:** `format(format(x)) == format(x)`.
- **Equivalencia semántica:** `segment(format(x))` es estructuralmente
  equivalente a `segment(x)`; el formateo no cambia los elementos renderizados.
- **Preservación:** frontmatter y contenido de code fences se copian sin
  modificar.

## GFM and inline content contract

This section defines the GitHub-Flavored Markdown (GFM) surface the render
pipeline must honor end to end (parse -> segment -> MJML -> HTML) with comrak,
the only parser (ADR-015).

### Inline HTML model (Paragraph / Heading)

- `Paragraph.text` and `Heading.text` carry **email-safe inline HTML**, not raw
  Markdown (see ADR-012).
- The only tags the serializer may emit are `strong`, `em`, `del`, `code`,
  `a` (with `href`) and `<br>`, plus the inline math wrapper and its inner
  email-safe tags described in [Math](#math).
  Text content is HTML-escaped; attribute values are escaped including quotes.
- Supported inline constructs: strong emphasis, emphasis, strikethrough
  (GFM `~~...~~` via `del`), inline code spans, links, autolinks (rendered as
  `a` with `mailto:` for email addresses), and soft/hard line breaks.
- Arbitrary user HTML is **not** passed through. This is a deliberate safety
  choice and differs from `emailmd`, which allows embedded HTML.

### Tables

- GFM tables are recognized from the pipe/header/separator syntax.
- **Alignment:** the separator row (`:---`, `:---:`, `---:`) sets per-column
  alignment (`left`, `center`, `right`, default) and must be preserved in the
  rendered table.
- **Cell content:** each cell is inline content and follows the inline HTML
  model above; cell text is escaped and may contain the allowed inline tags.
  Empty cells render empty, not as a lint error per cell.
- Alignment, borders and padding are email-safe (table-based), covered in the
  table element contract when that element is implemented.

### Task lists

- GFM task list items (`- [ ]` / `- [x]`) are recognized and rendered as list
  items whose checkbox is drawn with **table cells or text glyphs**, never with
  `<input>` or images. Images are avoided because many clients block them and
  inputs are stripped by clients.

### Strikethrough

- GFM `~~text~~` renders as `<del>text</del>` inside the inline HTML model.

### Autolinks

- GFM autolinks (bare URLs and `www.` links) and email addresses render as
  `a` elements. Email addresses use the `mailto:` scheme.

### Footnotes

- Footnotes are supported in two parts: a **reference** in the body (a
  superscript-style link to the note) and a **footnote section** at the end of
  the document listing the notes. Both are produced from the same parser
  extension/plugin so their numbering agrees.

### Emoji shortcodes

- GFM emoji shortcodes (`:smile:` and similar) are converted to their Unicode
  characters as text content. No images or external sprites are emitted.

### Parser

- comrak (`amail_md_comrak`) is the **only** parser (ADR-015). The segmented
  structure and inline HTML for all GFM constructs above are defined once
  against its token stream; there is no second implementation and no
  cross-parser parity dimension.
- A construct that the parser supports but the segmenter drops is a bug; the
  contract is verified against the comrak output only.

### Code highlighting policy

- Highlighting is an **optional** feature available through the
  `amail-md[highlight]` extra, which adds Pygments. Without the extra the
  library still renders code blocks.
- When enabled, highlighted code uses **inline styles** (no `<style>` blocks or
  external CSS) so it survives email clients, with a light theme by default.
- Only an explicit **language allowlist** is highlighted; unknown languages
  fall back to plain output rather than colored guesses.
- When Pygments is unavailable, or the language is not allowlisted, the block
  renders as plain `<pre><code>` and a warning is reported in the
  `warnings` output. Highlighting never turns a render into a hard failure.

#### Supported highlight languages

The allowlist is fixed and mirrors
`amail_md.infrastructure.adapters.highlight.SUPPORTED_LANGUAGES`
(case-insensitive). It lists canonical names plus their common Pygments
aliases:

<!-- BEGIN HIGHLIGHT_LANGUAGES -->
```text
python
py
javascript
js
typescript
ts
html
xml
css
json
yaml
yml
bash
sh
shell
zsh
ksh
go
rust
java
csharp
cs
c#
php
ruby
rb
sql
diff
```
<!-- END HIGHLIGHT_LANGUAGES -->

`text` and `plaintext` are **not** highlight languages and are not in the
allowlist. A `text` or `plaintext` fence renders as plain `<pre><code>`.

## Email directive containers (`:::`)

This section is the authoritative token contract for the email-only block
elements documented in `docs/email-structure.md`: `spacer`, `columns`, `column`,
`card`, `callout`, `kpis`, `steps`, `rating`, `chart` and `sparkline`. The comrak
parser must emit these tokens with this shape.
ADR-014 records the decision; ADR-015 makes comrak the only parser, so the
scanner lives in `crates/comrak_parser` and there is no Python preprocessor or
second parser to keep in parity.

### Token contract

Directives produce **atomic** tokens: `nesting = 0`, `tag = ""`, `info = ""`,
and nested content in `children`. Directive tokens start at column 1.

| Directive | `type` | `attrs` | `children` |
|---|---|---|---|
| `spacer` | `spacer` | optional `height` | `[]` |
| `columns` | `columns` | optional `gap` | `column` tokens in source order |
| `column` | `column` | optional `width` | normal block tokens of the body |
| `card` | `card` | none | normal block tokens of the body |
| `callout` | `callout` | optional `variant` | normal block tokens of the body |
| `kpis` | `kpis` | none | normal block tokens of the body (exactly one plain list) |
| `steps` | `steps` | none | normal block tokens of the body (exactly one task list) |
| `rating` | `rating` | `value` (`1`..`5`) | `[]` |
| `chart` | `chart` | none | normal block tokens of the body (exactly one plain list) |
| `sparkline` | `sparkline` | none | normal block tokens of the body (exactly one plain list) |

- `line`/`column` point at the opening directive line (1-based, first `:`), so
  directive tokens report `column = 1`.
- `content` is empty for all directive tokens.
- `attrs` contains a key only when authored. The parser never injects defaults;
  builders apply them: spacer height `24px`, columns gap `16px`, column width
  auto, callout variant `info`. For `rating`, the positional integer argument is
  stored as `attrs["value"]` (a decimal string such as `"4"`); the parser
  rejects a missing or out-of-range value instead of defaulting it. `chart` and
  `sparkline` take no opener argument and carry no `attrs`.
- `column`, `card` and `callout` children are the ordinary block tokens of the
  body (`paragraph_open` / `inline` / `paragraph_close`, `heading_*`, lists,
  fences, tables, buttons, images, math, ...) with their original positions.
  Inline children keep their normal shape. A `card` or `callout` token has no
  `column` children and a `column` token has no `card`/`callout` children.
  `kpis`, `steps`, `chart` and `sparkline` children are one ordinary list
  (`list_open`, `list_item_open`, `inline`, `list_item_close`, `list_close`)
  with its authored positions; `rating` has no children.

### Attribute syntax

```markdown
::: spacer height="32px"
:::

::: columns gap="24px"
::: column width="50%"
Contenido de la columna.
:::
:::

::: card
### Card title
Card body.
:::

::: callout warning
Security check: never share this code.
:::

::: kpis
- Revenue: $12,400
- Customers: 1,240
:::

::: steps
- [x] Account created
- [ ] Add a payment method
:::

::: rating 4
:::
```

- Opener: `:::` + at least one space + directive name, followed by either the
  directive's argument form or nothing, plus optional trailing whitespace.
- `spacer`, `columns` and `column` take zero or more whitespace-separated
  `key=value` pairs. Value: double-quoted or single-quoted (matching quotes
  stripped) or a bare token without whitespace. Quoted values are recommended
  and required when the value contains spaces.
- Recognized keys: `height` (spacer), `gap` (columns), `width` (column). Unknown
  keys are ignored and never reach `attrs`.
- `card`, `kpis`, `steps`, `chart` and `sparkline` take no argument.
- `callout` takes at most one optional **positional variant** token, one of
  `info`, `success`, `warning` or `error`. `key=value` pairs are not accepted for
  `callout`. The variant becomes `attrs["variant"]` only when authored.
- `rating` takes exactly one positional integer token in `1..5`. `key=value`
  pairs and extra tokens are not accepted; the value becomes `attrs["value"]`
  only when valid.
- Closer: a line containing only `:::` and optional surrounding whitespace.

### Card and callout semantics

`card` and `callout` are section-level content containers. They group ordinary
block Markdown (headings, paragraphs, lists, tables, buttons, images, dividers,
spacers, code and math) inside a visually distinct surface. They are **not**
layout containers: they do not replace `columns` and follow the same top-level,
fence-safe recognition rules as the other directives.

**Models.** Both are `EmailStructure` subclasses. The segmenter registers one
builder per directive and the MJML and plaintext registries register one renderer
per model:

| Element | Fields | Directive |
|---|---|---|
| `Card` | `children: list[EmailStructure]` | `::: card` |
| `Callout` | `children: list[EmailStructure]`, `variant: str` (default `"info"`) | `::: callout [variant]` |

**Card rendering.** A `card` renders as a section-level `<mj-section>` whose
surface uses the Theme v2 tokens: `background-color` = `surface_color`, a
`1px solid` border in `border_color`, `border-radius` = `content_radius`, and
`padding` = `card_padding`. The dedicated `card_padding` (24px) keeps a card
nested inside the outer content wrapper from doubling `content_padding`.
Children render through the shared node registry, in source order. Empty card
padding/border values fall back to the Theme v2 defaults. The card never emits
images or SVG for decoration.

**Callout rendering.** A `callout` renders as a section-level `<mj-section>` with
a tinted background, a 4px left accent border, and `content_padding`. Body text
uses the theme `text_color`. The `info` variant is theme-integrated: a neutral
`#F8FAFC` background with the theme `accent_color` as its left border. The other
variants keep a fixed semantic palette:

| Variant | Background | Accent border |
|---|---|---|
| `info` (default) | `#F8FAFC` | theme `accent_color` |
| `success` | `#ECFDF5` | `#047857` |
| `warning` | `#FFFBEB` | `#B45309` |
| `error` | `#FEF2F2` | `#B91C1C` |

`success`, `warning` and `error` stay semantic and independent of
`accent_color`, so a themed email keeps consistent status colours, while `info`
follows the document accent. Children render through the shared node registry;
no images, SVG or external assets are emitted.

**Plaintext.** A `card` contributes its children joined as ordinary blocks, in
source order, with no wrapper characters. A `callout` prefixes its body with a
label line and one blank line: `[INFO]`, `[SUCCESS]`, `[WARNING]` or `[ERROR]`
for the selected variant. A multi-block body is joined with the normal blank
line between blocks. The plaintext output never contains `:::`, `card` or
`callout` markers.

**Linter.** Every lint rule recurses into `Card.children` and
`Callout.children` exactly as it recurses into `ColumnCell.children`: the
container is yielded and each child is walked with its own source positions, so
nested buttons, images, links and headings are validated once. A finding is
never duplicated.

### Recognition and fallback

- Directives are recognized only at the document top level (column 1). Inside a
  `columns` body, `::: column` openers delimit cells. Inside a `column`, `card`
  or `callout` body, nested openers are out of scope.
- Every block closes with the **same number of colons** as its opener: a line
  containing only that run of colons plus optional whitespace. A cell opener
  uses its own marker length, so `::::` openers close with `::::`.
- A `columns` body may contain only whitespace and `column` directives. Anything
  else makes the whole `columns` malformed and literal.
- A `card` or `callout` body may contain normal block Markdown, but no nested
  `card`, `callout`, `columns` or `column`: MJML sections cannot nest sections.
  A nested directive opener makes the **whole outer container** malformed and
  literal, so no content is silently promoted or dropped.
- A `kpis` body must be exactly one plain list and a `steps` body exactly one
  task list; any other block, a nested directive opener, or an invalid item
  keeps the whole block literal. A `rating` body must be empty, and its opener
  must carry one integer in `1..5`.
- A `chart` body must be exactly one plain list of `Label: Value` items whose
  values are finite, non-negative numbers. A `sparkline` body must be exactly
  one list with at least one numeric item. When the structure is valid but the
  items fail validation (missing colon, non-numeric or negative chart value,
  non-numeric sparkline value, extra block), the builder returns the parsed body
  as a `List` fallback, so no content is dropped and no `:::` marker leaks.
- `:::` inside a fenced code block (``` or ~~~) is ignored at the document top
  level and while scanning a `column`, `card`, `callout`, `kpis` or `steps`
  body; fence content is preserved byte-for-byte.
- Malformed, unclosed or unknown containers remain literal Markdown: no
  exception, no dropped content. That includes a stray `:::`, an unknown name, a
  top-level `::: column`, and a `spacer` with a non-whitespace body. The whole
  malformed block stays literal, including any markers inside it.

### Executable test matrix

ACT-02 implements the parser cases (21, 25 and 28–32): the scanner emits the
`kpis`/`steps` token with the parsed body blocks and validates the `rating`
argument. The builder-level cases (22–24, 26–27) are enforced in ACT-03, which
turns a body that fails its list/colon/task-state rules into literal Markdown.
The exact input and expected tokens are the acceptance test; the table is the
source of truth for the tests.

| # | Case | Input | Expected tokens |
|---|---|---|---|
| 1 | Minimal spacer | `::: spacer` / `:::` | `[spacer]` at the opener line, `column=1`, `attrs={}`, `children=[]` |
| 2 | Spacer height | `::: spacer height="32px"` / `:::` | `[spacer]` with `attrs["height"]=="32px"` |
| 3 | Columns, two cells | `::: columns` / `::: column` / `Left` / `:::` / `::: column` / `Right` / `:::` / `:::` | `[columns]` at the opener line; `children` = `[column, column]`; each column wraps a `paragraph_open`/`inline`/`paragraph_close` with the body text |
| 4 | Column width and gap | `::: columns gap="24px"`, cells `::: column width="50%"` | `columns.attrs["gap"]=="24px"`; each `column.attrs["width"]=="50%"` |
| 5 | Nested blocks in a cell | a cell containing `### Title`, a bullet list and a fence | `column.children` contains `heading_open`/`inline`/`heading_close`, the list tokens and the `fence`, each at its original line |
| 6 | Positions | a heading paragraph before the container | Directive tokens use the opener line with `column=1`; every nested block token keeps its authored 1-based line (and comrak's real column) |
| 7 | Fence-safe | a fenced block whose content is `::: spacer` / `:::` | exactly one `fence` token containing both lines; no `spacer` token |
| 8 | Unclosed fallback | `::: columns` / `::: column` / `Left` (no closers) | no directive tokens; ordinary paragraph tokens containing the literal `:::` lines; no content lost |
| 9 | Unknown container | `::: alert` / `Body` / `:::` | no directive tokens; ordinary paragraph tokens containing the literal lines |
| 10 | Top-level `column` fallback | `::: column` / `Left` / `:::` | no directive tokens; ordinary paragraph tokens containing the literal lines |
| 11 | `spacer` body fallback | `::: spacer` / `Left` / `:::` | no directive tokens; ordinary paragraph tokens containing the literal lines |
| 12 | Same-length nesting | `:::: spacer` / `::::` | `[spacer]`; a `::::` opener is not closed by `:::` |
| 13 | Fence inside a cell | a `column` whose body is a fence containing `:::` | the cell contains exactly one `fence` token; the `:::` line does not close the cell |
| 14 | Minimal card | `::: card` / `Body` / `:::` | `[card]` at the opener line, `column=1`, `attrs={}`, `children` = paragraph tokens for `Body` |
| 15 | Card with blocks | a card body containing `### Title`, a list and a fence | `card.children` contains the heading, list and `fence` tokens at their original lines |
| 16 | Callout default | `::: callout` / `Body` / `:::` | `[callout]` at the opener line, `attrs={}`, `children` = paragraph tokens for `Body`; the builder defaults the variant to `info` |
| 17 | Callout variant | `::: callout warning` / `Body` / `:::` | `callout.attrs["variant"]=="warning"` |
| 18 | Unknown callout variant | `::: callout danger` / `Body` / `:::` | no directive tokens; ordinary paragraph tokens containing the literal lines |
| 19 | Nested container fallback | `::: card` / `::: callout` / `Body` / `:::` / `:::` | no `card`/`callout` tokens; the whole block stays literal, including every `:::` line |
| 20 | Card fence-safe | a `card` whose body is a fence containing `:::` | the card contains exactly one `fence` token; the `:::` line does not close the card |
| 21 | Minimal kpis | `::: kpis` / `- Revenue: $12,400` / `:::` | `[kpis]` at the opener line, `column=1`, `attrs={}`; `children` = one `bullet_list_open`/`list_item`/`list_close` group for the item |
| 22 | KPI split | `- Revenue: $12,400` inside `::: kpis` | the builder yields `KpiItem(label="Revenue", value="$12,400")` |
| 23 | KPI extra block | a `kpis` body with a paragraph after the list | no `kpis` token; ordinary paragraph tokens containing the literal `:::` lines |
| 24 | KPI item without colon | `- Revenue $12,400` inside `::: kpis` | no `kpis` token; the whole block stays literal |
| 25 | Minimal steps | `::: steps` / `- [x] Done` / `- [ ] Next` / `:::` | `[steps]` with one task list; the builder yields states `done`, `current` |
| 26 | Step state order | `[x]`, `[ ]`, `[ ]` | states `done`, `current`, `pending` |
| 27 | Steps normal bullets | `::: steps` / `- One` / `:::` | no `steps` token; the whole block stays literal |
| 28 | Rating value | `::: rating 4` / `:::` | `[rating]` at the opener line, `attrs["value"]=="4"`, `children=[]` |
| 29 | Rating out of range | `::: rating 6` / `:::` | no `rating` token; the whole block stays literal |
| 30 | Rating body fallback | `::: rating 4` / `Body` / `:::` | no `rating` token; the whole block stays literal |
| 31 | Data fence-safe | a fence containing `::: rating 4` / `:::` | exactly one `fence` token; no `rating` token |
| 32 | Data nested opener | `::: kpis` / `::: card` / `- Revenue: 1` / `:::` / `:::` | no `kpis`/`card` token; the whole outer block stays literal |

### Data components: `kpis`, `steps` and `rating`

`kpis`, `steps` and `rating` are atomic, top-level directives. They render as
email-safe tables inside `<mj-text>`, never as MJML sections, so they can live
at the top level or inside a `card`, a `callout` or a `column` cell without
nesting sections. None of them emits an image, SVG, external asset, stylesheet
or script.

#### Models

All three are `EmailStructure` subclasses registered in the segmenter builder
registry and the MJML/plaintext registries. `KpiItem` and `StepItem` are plain
immutable value objects, not `EmailStructure` nodes.

| Element | Fields | Directive |
|---|---|---|
| `Kpis` | `items: list[KpiItem]` | `::: kpis` |
| `KpiItem` | `label: str`, `value: str` | one `- Label: Value` item |
| `Steps` | `items: list[StepItem]` | `::: steps` |
| `StepItem` | `text: str`, `state: str` (`done`, `current`, `pending`) | one task item |
| `Rating` | `value: int` (1–5) | `::: rating N` |

- `KpiItem.label` and `KpiItem.value` are the trimmed halves of the item split
  at the first `:`. Inline Markdown is flattened to plain text; the renderer
  HTML-escapes both.
- `StepItem.text` is the item's visible text without the checkbox marker,
  flattened to plain text. `state` is `done` for `[x]`, `current` for the first
  unchecked `[ ]` item, and `pending` for the remaining unchecked items. A step
  list with no unchecked item has no `current` entry.
- `Rating.value` is the authored integer and is never defaulted.

#### Syntax and validation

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

- `kpis` and `steps` take no opener argument. `rating` takes exactly one
  positional integer token in `1..5`; the canonical form is `::: rating 4`
  followed by `:::`. The closing line is required for all three, like every
  other directive.
- `kpis` body: exactly one plain list (ordered or unordered, with no task items)
  and nothing else. Every item must contain `:` with a non-empty label and value
  after trimming; otherwise the whole block stays literal.
- `steps` body: exactly one list whose items are all GFM task items
  (`class="task-list-item"`). Normal bullets, a mixed list, or any extra block
  make the whole block literal.
- `rating` body: empty or whitespace only. A missing value, a non-integer, a
  value outside `1..5`, extra arguments, or any body content makes the whole
  block literal.
- A nested directive opener inside a `kpis` or `steps` body makes the whole
  outer block literal. Fenced code is skipped while scanning for the closer, so
  `:::` inside a fence never closes the block.

#### Rendering

**KPI tiles.** `<mj-text>` wraps a `role="presentation"` HTML table at
`width="100%"`. Items are laid out in rows of at most three: two KPIs use two
50% cells, and three or more use rows of three 33.33% cells. Every cell is
`vertical-align:top` and sized in percent, so the grid scales with the content
width. Each tile is a neutral surface: background `table_header_background`, a
`1px solid` border in `border_color`, `border-radius` from `border_radius` and
12px inner padding, so a money value such as `$4,905.20` still fits a
three-column grid. The value is 24px, weight 700 and `accent_color`, with
`white-space:nowrap` and a slight negative letter-spacing so it never wraps
mid-number. The label is a small caption (13px) in `muted_color`. Both are
HTML-escaped text.

**Step tracker.** `<mj-text>` wraps a `role="presentation"` table with one row
per step. A narrow marker cell carries a text glyph with an `aria-label`
(`✓` done, `→` current, `○` pending) and a label cell carries the step text.
Done markers use `accent_color` with the label in `muted_color`; the current
marker and label use `accent_color` with a `600` weight; pending markers use
`muted_color` with the label in `text_color`. Rows use `font_size`,
`line_height` and `table_cell_padding`.

**Rating.** `<mj-text>` renders five Unicode stars: filled `★` (U+2605) in
`accent_color` and empty `☆` (U+2606) in `muted_color`, wrapped in a
`role="img"` span whose `aria-label` is `"N out of 5"`. A visible caption
`"N out of 5"` in `muted_color` follows the stars. No image, SVG or star font is
used.

#### Plaintext

- `kpis`: one `Label: Value` line per item, joined with single newlines.
- `steps`: one line per item, `[x] <text>` for done, `[→] <text>` for current
  and `[ ] <text>` for pending.
- `rating`: `★★★★☆ (4/5)` (five glyphs, filled then empty, plus the numeric
  score).

#### Linter

`Kpis`, `Steps` and `Rating` are leaves: they hold value objects, not nested
`EmailStructure` children. The linter yields them but does not recurse into
them, and the parser guarantees their values, so no new lint rule is required.

#### Nesting and fallback

- Recognized only at the document top level, like the other directives.
- May appear inside `card`, `callout` or `column`; they cannot contain a
  section, container or another directive.
- An invalid body or argument, an unknown name, an unclosed block or a nested
  opener leaves the entire block as literal Markdown; no content is dropped.

### Charts and sparklines: `chart` and `sparkline`

`chart` and `sparkline` are atomic, top-level directives for data visualization.
They render as email-safe tables and Unicode glyph runs inside `<mj-text>`, never
as MJML sections, and never emit an image, SVG, external asset, stylesheet or
script. They can live at the top level or inside a `card`, a `callout` or a
`column` cell without nesting sections.

#### Models

Both are `EmailStructure` subclasses registered in the segmenter builder
registry and the MJML/plaintext registries. `ChartItem` is a plain immutable
value object, not an `EmailStructure` node.

| Element | Fields | Directive |
|---|---|---|
| `Chart` | `items: list[ChartItem]` | `::: chart` |
| `ChartItem` | `label: str`, `value: float` | one `- Label: Value` item |
| `Sparkline` | `values: list[float]` | `::: sparkline` |

- `ChartItem.label` is the trimmed text before the first `:`. `ChartItem.value`
  is the trimmed text after it, parsed as a float; it must be finite and
  non-negative (`>= 0`). Inline Markdown is flattened to plain text; the
  renderer HTML-escapes the label.
- `Sparkline.values` are the list items parsed as finite floats, in source
  order. Negative and zero values are allowed; at least one value is required.

#### Syntax and validation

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

- `chart` and `sparkline` take no opener argument. The closing line is required,
  like every other directive.
- `chart` body: exactly one plain list (ordered or unordered, no task items) and
  nothing else. Every item must contain `:` with a non-empty label and a value
  that parses as a finite, non-negative number after trimming. An invalid item
  or extra block returns the parsed body as a `List` fallback.
- `sparkline` body: exactly one plain list with at least one item and nothing
  else. Every item must be a single finite numeric value after trimming. An
  invalid item, an empty body or an extra block returns the parsed body as a
  `List` fallback.
- A nested directive opener inside the body makes the whole outer block literal.
  Fenced code is skipped while scanning for the closer, so `:::` inside a fence
  never closes the block.

#### Rendering

**Chart.** `<mj-text>` wraps a `role="presentation"` HTML table at
`width="100%"` with one row per item and three cells:

- a label cell (~30% width) in `muted_color`, using the body `font_size` and
  truncated with CSS ellipsis when needed;
- a track/bar cell filling the remaining width: a track in
  `table_header_background` with a `1px solid` `border_color` edge and a nested
  `<td>`/`<div>` bar whose inline `background` is `accent_color`, `height` about
  `10px`, and width the item's percentage of the maximum value;
- a value cell, right-aligned, in `text_color` at the body `font_size`.

The bar width is `value / max * 100%` of the available track. A zero value
renders an empty bar (`0%`). When every value is zero, the maximum is treated as
zero and every bar is empty, so no division by zero occurs. Padding and vertical
rhythm come from the Theme v2 tokens (`table_cell_padding`, `block_spacing`,
`font_size`). No image is used.

**Sparkline.** `<mj-text>` renders one Unicode block glyph per value from the
eight-level set `▁▂▃▄▅▆▇█`, in `accent_color`. Values are normalized between the
series minimum and maximum with `index = round((value - min) / (max - min) * 7)`
into `▁▂▃▄▅▆▇█`; the minimum maps to `▁` and the maximum to `█`. When all values
are equal, every glyph is the middle block `▄`. The glyph run is wrapped in a
`role="img"` span whose `aria-label` lists the values and the `min–max` range,
so the trend is readable to assistive technology. No image, SVG or chart library
is used.

#### Plaintext

- `chart`: one line per item, `Label: █████ Value`, where the run of `█` has
  `round(value / max * 10)` blocks (at least one block for a positive value and
  no block for zero); a series of only zeros draws no bars.
- `sparkline`: the same glyph run as the HTML followed by the numeric range, for
  example `▁▄▂▅█ 12–28`.

#### Linter

`Chart` and `Sparkline` are leaves: they hold value objects, not nested
`EmailStructure` children. The linter yields them but does not recurse into
them, and the parser/builder guarantees their values, so no new lint rule is
required.

#### Nesting and fallback

- Recognized only at the document top level, like the other directives.
- May appear inside `card`, `callout` or `column`; they cannot contain a
  section, container or another directive.
- An invalid body, an unknown name, an unclosed block or a nested opener leaves
  the entire block as literal Markdown; a structurally valid block whose list or
  items fail validation returns the parsed body as a `List` fallback, so no
  content is dropped and no `:::` marker leaks.

#### Executable test matrix (charts)

ACT-02 covers the parser cases (33, 34, 40 and 41); ACT-03 covers the builder,
scaling, glyph and plaintext cases (35–39).

| # | Case | Input | Expected |
|---|---|---|---|
| 33 | Minimal chart | `::: chart` / `- Groceries: 420` / `:::` | `[chart]` at the opener line, `column=1`, `attrs={}`; children = one plain list |
| 34 | Minimal sparkline | `::: sparkline` / `- 12` / `:::` | `[sparkline]` at the opener line, `column=1`, `attrs={}`; children = one plain list |
| 35 | Chart item split | `- Groceries: 420` inside `::: chart` | `ChartItem(label="Groceries", value=420.0)` |
| 36 | Chart non-negative | `- Debt: -20` inside `::: chart` | invalid item; parsed body returned as a `List` fallback |
| 37 | Sparkline numeric | `- 12` under `::: sparkline` | `Sparkline(values=[12.0])` |
| 38 | Sparkline non-numeric | `- high` under `::: sparkline` | invalid item; parsed body returned as a `List` fallback |
| 39 | Chart extra block | a paragraph after the list | parsed body returned as a `List` fallback |
| 40 | Data fence-safe | a fence containing `::: chart` / `:::` | exactly one `fence` token; no `chart`/`sparkline` token |
| 41 | Nested opener | `::: chart` / `::: card` / `- A: 1` / `:::` / `:::` | no `chart`/`card` token; the whole outer block stays literal |

## Math

This section extends the content contract with the inline math wrapper and the
`MathBlock` element. ADR-017 records the decision (its diagram parts are
superseded by [ADR-018](../adrs/018-remove-diagrams.md)) and the user guide is
[Math](../math.md). Everything here renders as email-safe HTML and never
produces images, SVG, MathML, data URIs, external assets, stylesheets, scripts or
Node/browser work.

### Elements

| Element | Fields | Source |
|---|---|---|
| `MathBlock` | `tex: str` | a paragraph containing only `$$...$$` |

- `MathBlock.tex` is the exact authored TeX without the surrounding `$$`
  delimiters; surrounding whitespace and newlines are trimmed.
- `MathBlock` is registered in the segmenter builder registry and the MJML
  render registry like every other element. A missing renderer is a hard error.
- The segmenter dispatches `$$`-only paragraphs to `MathBlock` before the generic
  `Paragraph` builder. A ```` ```mermaid ```` fence is an ordinary `Code` block.

### Inline math

- Math is recognized in `text` content of a paragraph or heading, before HTML
  escaping. It is never recognized inside `code_inline`, code fences, link
  destinations or raw HTML.
- The tokenizer reads the `inline` token's raw `content` because comrak
  preserves `\$` there; the unescaped `text` children alone cannot distinguish
  an escaped dollar.
- Required wrapper:

  ```html
  <span class="math" role="math" data-tex="x^2">x<sup>2</sup></span>
  ```

- `data-tex` is the authored TeX, HTML-escaped (`&`, `<`, `>`, `"`, `'`), and
  is the source the plaintext renderer uses to recover readable math.
- Inner content may use only `sup`, `sub`, `table`/`tbody`/`tr`/`td`, `span`
  and text, with inline styles. No `img`, `svg`, `math`, `style`, `script` or
  external URL may appear.
- `$` is a delimiter only when: the opening `$` is unescaped and followed by a
  non-whitespace character other than `$`; the closing `$` is unescaped and
  preceded by a non-whitespace character; the closing `$` is not followed by a
  digit; and both are on one source line. Anything else is literal text.
- `\$` renders a literal `$` and never delimits. `\(...\)` and `\[...\]` are
  not supported and stay literal.

Supported TeX subset (whitespace between tokens is insignificant;
`\text{...}` preserves its content):

| Construct | Syntax | Rendering |
|---|---|---|
| Superscript | `x^2`, `x^{2n}` | `x<sup>2</sup>`, `x<sup>2n</sup>` |
| Subscript | `x_i`, `x_{i+1}` | `x<sub>i</sub>`, `x<sub>i+1</sub>` |
| Fraction | `\frac{a}{b}` | inline table, numerator over denominator |
| Square root | `\sqrt{x}` | `√x`; compound radicand `√(x+1)` |
| Text | `\text{...}` | escaped literal text |
| Greek | `\alpha` … `\Omega` | Unicode Greek letters |
| Operators | `\times \pm \le \ge \ne \infty` | `× ± ≤ ≥ ≠ ∞` |
| Arrows | `\to \rightarrow \leftarrow \leftrightarrow \Rightarrow \Leftarrow \uparrow \downarrow` | `→ ← ↔ ⇒ ⇐ ↑ ↓` |

Aliases: `\leq` = `\le`, `\geq` = `\ge`, `\neq` = `\ne`. The exact Greek set
is listed in ADR-017 and the user guide.

In HTML a square root is the Unicode `√` followed by an inline overline span
around the rendered radicand (for example
`√<span style="text-decoration:overline">x</span>`). In plaintext the same
radicand renders `√x`, or `√(x+1)` when compound.

Invalid input:

- An unknown command is emitted literally (HTML-escaped) and parsing continues;
  `$\sum x$` shows `\sum x`.
- Unbalanced braces or another structural error render the whole expression as
  escaped literal source inside the wrapper, keeping `data-tex`.
- An empty `$$` block is not recognized and stays literal.
- Math problems never raise and never produce a lint warning.

### Display math

- A paragraph becomes `MathBlock` when its trimmed inline content consists only
  of a `$$`-delimited sequence, on one line (`$$x^2$$`) or across lines.
- A `$$` sequence that shares a paragraph with other text is literal text.
- Rendering uses a block wrapper:

  ```html
  <div class="math math-display" role="math" data-tex="\frac{a}{b}">…</div>
  ```

  The inner content follows the same subset and rules as inline math.

### Plaintext

- Inline and display math are rendered from `data-tex` / `MathBlock.tex`, not
  from the HTML: superscripts/subscripts use Unicode when every character has a
  mapping (`x²`, `x₁`), otherwise `^(...)` / `_(...)`; fractions use `a/b` with
  parentheses around compound sides (`(a+1)/(b-1)`); square roots use `√x` /
  `√(x+1)`; Greek and operators use their Unicode characters; `\text{...}`
  renders its content verbatim.
- Plaintext never contains HTML tags, `$`, `$$` or `\command`.

### Guarantee

For math the pipeline must never emit `<img>`, `<svg>`, `<math>`,
`<object>`, `<embed>`, `<iframe>`, `<style>`, `<link>` or `<script>`, a `data:`
URI, an external `src`, or CSS `url()`, `@import`, `position`, `flex` or `grid`.
All visual structure is text, Unicode and nested tables with inline styles.

## Web playground ↔ render API (browser contract)

Summary only; the full client behaviour is implemented in ACT-04 and the
deployment runbook lives with `playrun/`.

### Site layout and base paths

- The playground is served at the site root (`/`) and the docs at `/docs/`.
- Static assets use the Vite base `/amail_md/` in production builds and `/` in
  local development. Both are overridable with `SITE_BASE`.
- Internal links are derived from `import.meta.env.BASE_URL`, never hard-coded
  with a leading slash. `docsHref()` resolves to `/amail_md/docs/` under the
  Pages base and `/docs/` in development.

### Live render request

- Endpoint base: `VITE_PLAYGROUND_API_BASE` (absolute `https://` URL injected
  at build time; an empty or whitespace-only value means fixtures only, and
  trailing slashes are stripped before use).
- Request: `POST {base}/render` with
  `Content-Type: application/json` and body `{"markdown": "<source>"}`.
- Default client timeout: **20 000 ms**. The request runs under an
  `AbortController`; an optional caller `AbortSignal` is combined with the
  timeout so either one cancels the fetch.

#### Success response

`200` with a JSON object. `html` is always present and required; the other keys
are defaulted by the server when absent so the payload stays backwards
compatible.

```json
{
  "html": "<!doctype html>...",
  "text": "Welcome\n\nRead the guide (https://example.com/guide) ...",
  "meta": { "accent_color": "#0F766E" },
  "warnings": [
    {
      "line": 3,
      "column": 1,
      "code": "LINK_RELATIVE_URL",
      "message": "Link uses relative URL: /x",
      "suggestion": "Use an absolute URL",
      "severity": "warning"
    }
  ]
}
```

| Field | Type | Meaning |
|---|---|---|
| `html` | `string` | Email-safe HTML document; **required**. |
| `text` | `string` | Rendered plaintext from `markdown_to_email(...)["text"]` (ADR-016); defaults to `""`. |
| `meta` | `object` | Resolved theme mapping; defaults to `{}`. |
| `warnings` | `array` | Lint/highlight findings as plain JSON objects; defaults to `[]`. |

#### Server error shapes (FastAPI)

- `400` for empty or whitespace-only Markdown, body `{"detail": "<message>"}`.
- `422` for a missing or non-string `markdown` field; FastAPI's `detail` is an
  array of validation objects.
- The client surfaces the `detail` text without breaking the page.

#### Client error model

`renderMarkdown` rejects with a typed `RenderError` whose `kind` is one of:

| `kind` | When | Extra fields |
|---|---|---|
| `http` | Non-2xx response. | `status`, `detail` (joined detail when present). |
| `network` | Fetch rejects before a response (DNS, CORS, offline). | — |
| `timeout` | The client timeout elapses first. | — |
| `aborted` | The caller's `AbortSignal` fires first. | — |
| `invalid` | Body is not JSON or lacks a string `html`. | — |

- Transport errors (`network`, `timeout`, `aborted`) and `invalid` payloads
  fall back to the generated fixtures and show an actionable notice; an `http`
  error is shown as a request failure.
- `isLiveConfigured` is true only when the trimmed `VITE_PLAYGROUND_API_BASE`
  is non-empty; otherwise the playground runs on fixtures alone.

#### CORS

- The Cloud Run service must allow the site origin through
  `PLAYRUN_ALLOWED_ORIGINS`, a comma-separated allowlist. It defaults to
  `http://localhost:5173,http://127.0.0.1:5173`; blank values fall back to that
  default. Production sets it to `https://aros-team.github.io`.
- The middleware allows the methods `GET`, `POST`, `OPTIONS` and the
  `Content-Type` request header, so the browser preflight for the JSON `POST`
  succeeds. Origins outside the allowlist receive no
  `access-control-allow-origin` header.

### Fixtures and preview isolation

- Build-time fixtures are generated from the real library with
  `markdown_to_email` and committed under `web/src/data/`; CI fails when a
  fresh export differs from the committed file.
- Rendered email HTML is shown in a sandboxed iframe with no `allow-scripts`,
  no same-origin access and no top-level navigation. Links may open a new tab
  (`allow-popups` plus an injected `<base target="_blank">`), but they can never
  replace the preview. Untrusted Markdown cannot execute in the site origin.

### Sample fixture contract

The playground's first paint and outage fallback are generated from curated
Markdown samples rendered by the real Python library. This section defines the
source, the generated artifact and the drift gate.

**Source location**

- Curated samples live in `samples/` at the repository root: one standalone
  Markdown file per sample. The file stem is the sample `id`.
- Each file starts with a closed YAML frontmatter block used **only** for theme
  configuration. Allowed keys are `font_family`, `h1_font_family` through
  `h6_font_family`, `background_color`, `text_color`, `accent_color`,
  `border_radius`, `content_width` and `resources-origin`. Send metadata
  (`subject`, `preheader`, recipients, headers) is not part of the contract and
  must not appear.
- Sample Markdown may use any construct documented in `docs/email-structure.md`
  and the GFM contract above. External URLs must be absolute; images, when
  present, must use an absolute `https://` URL.

**Generated file**

- `web/src/data/samples.generated.json` is produced by
  `scripts/export_playground_samples.py`, which calls
  `markdown_to_email(source)` once per sample. It is committed and never
  hand-edited.
- A typed loader at `web/src/data/samples.ts` imports the JSON and exposes a
  `Sample` interface, a readonly `samples` array, `DEFAULT_SAMPLE_ID` and
  `getSample(id)`. Unknown ids fall back to the default sample.

**Field schema**

```json
{
  "schemaVersion": 1,
  "samples": [
    {
      "id": "newsletter",
      "label": "Newsletter",
      "description": "Human-readable summary shown in the selector.",
      "markdown": "---\\n...\\n---\\n\\n# ...",
      "html": "<!doctype html>...",
      "text": "Welcome\\n\\nRead the guide (https://example.com/guide) ...",
      "warnings": [],
      "meta": { "font_family": "...", "accent_color": "#0F766E" }
    }
  ]
}
```

| Field | Type | Meaning |
|---|---|---|
| `schemaVersion` | `int` | Fixture schema version; currently `1`. |
| `samples` | `array` | Ordered list; the order is fixed by the exporter. |
| `samples[].id` | `string` | Stable kebab-case id equal to the source file stem; unique. |
| `samples[].label` | `string` | Short display name for the selector. |
| `samples[].description` | `string` | One-sentence summary of what the sample demonstrates. |
| `samples[].markdown` | `string` | Exact UTF-8 source, including frontmatter. |
| `samples[].html` | `string` | `markdown_to_email(...)["html"]`, the email-safe document. |
| `samples[].text` | `string` | Rendered plaintext from `markdown_to_email(...)["text"]` (ADR-016). |
| `samples[].warnings` | `array` | Linter/highlight findings as objects with `line`, `column`, `code`, `message`, `suggestion`, `severity`. Curated samples must be empty. |
| `samples[].meta` | `object` | Resolved theme mapping from `markdown_to_email`. |

**Determinism rules**

- The sample order is fixed by `SAMPLES` in the exporter:
  `newsletter`, `welcome`, `product-launch`, `gfm-showcase`, `transactional`,
  `blank`.
- Serialization uses
  `json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False)` plus one
  trailing newline.
- No timestamp, absolute path, host name, random value or other
  machine-specific data is written. Two runs with the same library and samples
  are byte-identical.

**Drift gate**

- `uv run python scripts/export_playground_samples.py` rewrites
  `web/src/data/samples.generated.json`.
- `uv run python scripts/export_playground_samples.py --check` compares a fresh
  serialization with the committed file. Exit `0` means up-to-date; exit `1`
  means the file is stale or missing. `--check` never rewrites.
- `--out PATH` writes (or checks) an alternate path for tests.
- CI runs `--check` so the fallback cannot drift from the library.

## Internal pipeline contract

- `ComrakParser.parse(source) -> list[GenericToken]` (port-backed adapter).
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

### `amail-md render [--text] [--html] [-o PATH] FILE`

- `FILE` is a path; `-` reads Markdown from stdin.
- Default output is email HTML. `--html` selects HTML explicitly and wins when
  both flags are given.
- `--text` prints the **rendered plaintext** (`markdown_to_email(...)["text"]`,
  see [Plaintext (`text`) contract](#plaintext-text-contract)), not the original
  Markdown source. Frontmatter is excluded.
- `-o/--output PATH` writes the selected output to a file instead of stdout.

### `amail-md format [--write] [--check] FILE` (optional, typer)

- `FILE` is a path; `-` reads Markdown from stdin.
- Sin flags: imprime el Markdown canónico en stdout (no escribe el archivo).
- `--write`: reescribe el archivo en su lugar.
- `--check`: no escribe; solo comprueba. Códigos de salida:
  - `0` — el archivo ya está formateado (no cambiaría).
  - `1` — el archivo cambiaría al formatearse.
  - `2` — el archivo no existe.

## Non-contracts / notes

- No network API, no persistence schema.
- MJML output structure is an internal implementation detail; HTML output is
  the observable contract.
