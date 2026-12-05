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
- **Supported code languages** (case-insensitive): `python`, `javascript`,
  `js`, `typescript`, `ts`, `bash`, `sh`, `html`, `css`, `json`, `sql`,
  `text`, `plaintext`. An unset `Code.language` is not a finding.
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
  - `text` (str): actualmente la fuente original (texto plano es tema futuro).
  - `meta` (dict): configuración resuelta (actualmente placeholder `{}`).
  - `warnings` (list): warnings de lint/parseo (actualmente placeholder `[]`).
- **Frontmatter/config:** solo configuración del correo (tema/layout/estilos/componentes/variables de plantilla).
  No incluye metadata de envío como `subject`, `preheader`, destinatarios o headers.
- **Recursos:** se puede declarar `resources-origin` (opcional). Si existe, los recursos relativos se
  resuelven contra ese origen; las URLs absolutas externas siguen permitidas. La librería no aloja ni
  descarga assets, solo resuelve/aplica rutas.
- **Fuentes:** las fuentes pueden declararse como nombre (`"Arial, sans-serif"`) o como recurso/ruta
  (`fonts/worksans.woff2`, URL absoluta o relativa). Las rutas relativas se resuelven con `resources-origin`.
- **Defaults de estilo:** los encabezados (`h1`-`h6`) se renderizan en negrita por defecto.
- **Stability:** nombres de claves = contrato público; valores pueden enriquecerse.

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
pipeline must honor end to end (parse -> segment -> MJML -> HTML) and the
fallback-parser parity that keeps output identical regardless of the selected
parser.

### Inline HTML model (Paragraph / Heading)

- `Paragraph.text` and `Heading.text` carry **email-safe inline HTML**, not raw
  Markdown (see ADR-012).
- The only tags the serializer may emit are `strong`, `em`, `del`, `code`,
  `a` (with `href`) and `<br>`. Text content is HTML-escaped; attribute values
  are escaped including quotes.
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

### Fallback-parser parity

- The default parser (comrak) and the fallback (`markdown-it-py`) must produce
  **equivalent** segmented structure and inline HTML for all GFM constructs
  above. Where a construct is a comrak capability, the fallback enables the
  matching `markdown-it-py` plugin so parity holds.
- Parity is a contract, not a best effort: a construct supported by one parser
  and silently dropped by the other is a bug.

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
  at build time; an empty value means fixtures only).
- Request: `POST {base}/render` with
  `Content-Type: application/json` and body `{"markdown": "<source>"}`.
- Success: `200` with `{"html": "<email-safe HTML document>"}`.
- Client errors: `400` for empty Markdown and `422` for a missing or non-string
  `markdown` field; the client surfaces the message without breaking the page.
- Transport errors (network, CORS, timeout, abort) fall back to the generated
  fixtures and show an actionable notice.
- CORS: the Cloud Run service must allow the Pages origin through
  `PLAYRUN_ALLOWED_ORIGINS`; the browser preflights the JSON `POST`.

### Fixtures and preview isolation

- Build-time fixtures are generated from the real library with
  `markdown_to_email` and committed under `web/src/data/`; CI fails when a
  fresh export differs from the committed file.
- Rendered email HTML is shown in a sandboxed iframe with no `allow-scripts`
  permission, so untrusted Markdown cannot execute in the site origin.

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
