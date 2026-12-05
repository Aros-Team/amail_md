# Backlog

> User stories live here. Write them coarse: a want, the value behind it, and
> the acceptance bullets you already know. Open questions are expected.
>
> The orchestrator derives activities and tasks from a story **only after you
> pick it**. Do not pre-decompose the whole backlog.
>
> Status: `pending` | `active` | `awaiting-approval` | `done` | `dropped`
> Exactly one story may be `active` at a time.

---

## US-006 — Renderizar correctamente el contenido Markdown en el HTML de email

- status: pending
- value: la librería cumple su promesa básica: convertir Markdown en un email HTML usable con el contenido visible.
- acceptance:
  - Un Markdown con todos los elementos soportados hoy (heading, paragraph, link, image, button, list, quote, code, table, divider, spacer, columns) produce HTML donde el contenido aparece (no vacío).
  - `markdown_to_email()` devuelve HTML que contiene el texto/atributos esperados para cada elemento soportado.
  - Se cubre con tests automatizados.
- open questions:
  - Ninguna.

---

## US-001 — Refactorizar el linter al pipeline del segmenter

- status: pending
- value: el linter opera sobre la misma estructura parseada/segmentada que el resto del pipeline, eliminando drift por regex (ej. sintaxis de botones) y facilitando extender reglas.
- acceptance:
  - `verify_markdown()` usa el pipeline del segmenter (parse -> segment -> lint rules) en lugar de regex sobre texto crudo.
  - Las reglas de lint operan sobre objetos `EmailStructure`.
  - La detección de botones usa la misma sintaxis que el segmenter (`{.button}`).
  - Los tests pasan (se permite ajustar contrato porque no hay usuarios/producción aún).
- open questions:
  - Ninguna (decisión: se permite cambiar el contrato de `verify_markdown()` si hace falta; no hay usuarios en producción).

---

## US-002 — Configurar frontmatter de tema y exponer warnings en `markdown_to_email`

- status: pending
- value: los consumidores pueden configurar el tema/renderizado del email por frontmatter y recibir warnings de lint desde la misma llamada.
- acceptance:
  - `markdown_to_email()` parsea frontmatter YAML como configuración de tema/renderizado (no metadata de envío).
  - Soporta `resources-origin` opcional: recursos relativos se resuelven contra ese origen; URLs absolutas siguen permitidas.
  - La resolución de tema funciona con config de frontmatter.
  - Los warnings del linter se recolectan en `result['warnings']`.
  - `meta` contiene la configuración resuelta (no `subject`/`preheader`).
- esquema base confirmado (global + overrides por componente): `font_family`, `h1_font_family`..`h6_font_family` (fallback a `font_family`), `background_color`, `text_color`, `accent_color`, `border_radius`, `content_width`, `resources-origin`. Headings en negrita por defecto.
- decisión: argumento `config` (no `theme`) con `config_override` bool. Si hay frontmatter y `config_override=False`, se ignora `config`; si `config_override=True`, `config` reemplaza frontmatter. Si no hay frontmatter, se usa `config`.
- open questions:
  - Ninguna pendiente de esta decisión.

---

## US-003 — Completar los códigos de error faltantes del linter

- status: pending
- value: los autores obtienen diagnósticos accionables para los errores estructurales comunes documentados en linter.md.
- acceptance:
  - Se implementan los códigos planeados (BUTTON_MISSING_TEXT, IMAGE_MISSING_SRC, HEADING_INVALID_LEVEL, TABLE_EMPTY, CODE_BLOCK_UNSUPPORTED, LINK_EMPTY_TEXT, BUTTON_TEXT_LONG, HEADING_EMPTY, PARAGRAPH_EMPTY).
  - Cada código tiene una regla de lint que opera sobre `EmailStructure` y tests.
  - Severidad: error = `BUTTON_MISSING_TEXT`, `IMAGE_MISSING_SRC`, `HEADING_INVALID_LEVEL`, `LINK_EMPTY_TEXT`; warning = `TABLE_EMPTY`, `CODE_BLOCK_UNSUPPORTED`, `BUTTON_TEXT_LONG`, `HEADING_EMPTY`, `PARAGRAPH_EMPTY`.
- open questions:
  - Depende de que US-001 (refactor del linter) esté resuelta.

---

## US-004 — Migrar el CLI a typer

- status: pending
- value: el CLI coincide con la dependencia opcional declarada y tiene una UX clara y precisa; la librería se comporta como librería.
- acceptance:
  - El CLI usa `typer` en lugar de `argparse`.
  - `render` produce HTML por defecto y `--text` para texto plano; el help coincide con el comportamiento.
  - La dependencia opcional `typer` funciona (`pip install amail-md[cli]`).
  - Se mantiene el entry point `amail-md`.
  - Separación clara: importar la librería no arrastra el CLI ni sus dependencias; el CLI es para humanos/agentes que quieran validar correos.
- open questions:
  - Ninguna.

---

## US-007 — Crear playrun (API) para probar la librería

- status: pending
- value: validar el funcionamiento real de la librería con un caso de uso concreto.
- acceptance:
  - Existe un proyecto bajo `playrun/` con una API simple en FastAPI.
  - La API recibe correos en Markdown y devuelve HTML optimizado.
  - El proyecto incluye empaquetado para Docker.
  - CI configurado para el playrun.
  - Imagen Docker publicada en GitHub Packages (GHCR).
  - Sirve como prueba manual/integración del uso de la librería.
- open questions:
  - Ninguna.

---

## US-008 — Benchmark de rendimiento vs `emailmd`

- status: pending
- value: tener certeza de la rapidez de `amail-md` frente a una alternativa (`emailmd`) y detectar regresiones.
- acceptance:
  - Existe un benchmark reproducible que compara `amail-md` vs `emailmd`.
  - Mide al menos tiempo de renderizado/conversión para casos representativos.
  - Los resultados quedan documentados (cómo correrlo y salida esperada).
- open questions:
  - ¿Qué casos de prueba (tamaño/complejidad del Markdown) y qué métricas exactas (tiempo medio, p95, memoria)?

---

## US-009 — Agregar formatter de Markdown de email

- status: pending
- value: los usuarios/agentes pueden normalizar el formato de sus correos Markdown de forma consistente antes de validarlos/enviarlos.
- acceptance:
  - Existe un formatter para el Markdown soportado por la librería.
  - Se puede usar desde la API de la librería (sin depender del CLI).
  - El CLI puede exponer el formatter como comando opcional.
  - El formateo no cambia el significado del contenido.
- open questions:
  - ¿Qué reglas de formato mínimas (saltos de línea, espacios, estilo de listas, etc.)?

---

## How to add a story

1. Append a `## US-00N — Title` section.
2. Fill `status`, `value`, `acceptance` and `open questions`.
3. Do not write activities or tasks here; that is the orchestrator's job.

## US-005 — Migrate type checking from mypy to ty (Astral)

- status: done
- value: faster, modern type checking aligned with the uv/Astral toolchain.
- acceptance:
  - Dev dependency uses `ty` instead of `mypy`.
  - `tool.mypy` config removed/replaced with `tool.ty` as needed.
  - Harness gates run `uv run ty check src` (not mypy).
  - AGENTS/docs/harness references updated to ty.
  - `uv run ty check src` passes on current codebase.
- open questions:
  - None (pre-approved by user).
