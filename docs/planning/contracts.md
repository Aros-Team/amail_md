# Contracts — amail-md

## Public Python API (library contract)

### `verify_markdown(source: str) -> list[ValidationError]`

- **Input:** Markdown source string (may include YAML frontmatter in future).
- **Output:** list of `ValidationError` (empty means no findings).
- **Error model:** `ValidationError` has `line`, `column`, `code`, `message`,
  `suggestion`, `severity` (`"error" | "warning"`).
- **Current behavior:** regex-based checks for relative URLs (links/images/
  buttons) and missing image alt text. (Planned refactor to segmenter-based
  rules — see backlog US-001/US-003.)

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
