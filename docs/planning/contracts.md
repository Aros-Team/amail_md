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

## Non-contracts / notes

- No network API, no persistence schema.
- MJML output structure is an internal implementation detail; HTML output is
  the observable contract.
