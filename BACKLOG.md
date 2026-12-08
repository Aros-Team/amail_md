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

- status: done
- value: la librería cumple su promesa básica: convertir Markdown en un email HTML usable con el contenido visible.
- acceptance:
  - Un Markdown con todos los elementos soportados hoy (heading, paragraph, link, image, button, list, quote, code, table, divider, spacer, columns) produce HTML donde el contenido aparece (no vacío).
  - `markdown_to_email()` devuelve HTML que contiene el texto/atributos esperados para cada elemento soportado.
  - Se cubre con tests automatizados.
- open questions:
  - Ninguna.

---

## US-001 — Refactorizar el linter al pipeline del segmenter

- status: done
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

- status: done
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

- status: done
- value: los autores obtienen diagnósticos accionables para los errores estructurales comunes documentados en linter.md.
- acceptance:
  - Se implementan los códigos planeados (BUTTON_MISSING_TEXT, IMAGE_MISSING_SRC, HEADING_INVALID_LEVEL, TABLE_EMPTY, CODE_BLOCK_UNSUPPORTED, LINK_EMPTY_TEXT, BUTTON_TEXT_LONG, HEADING_EMPTY, PARAGRAPH_EMPTY).
  - Cada código tiene una regla de lint que opera sobre `EmailStructure` y tests.
  - Severidad: error = `BUTTON_MISSING_TEXT`, `IMAGE_MISSING_SRC`, `HEADING_INVALID_LEVEL`, `LINK_EMPTY_TEXT`; warning = `TABLE_EMPTY`, `CODE_BLOCK_UNSUPPORTED`, `BUTTON_TEXT_LONG`, `HEADING_EMPTY`, `PARAGRAPH_EMPTY`.
- open questions:
  - Depende de que US-001 (refactor del linter) esté resuelta.

---

## US-004 — Migrar el CLI a typer

- status: done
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

- status: done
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

- status: done
- value: tener certeza de la rapidez de `amail-md` frente a una alternativa (`emailmd`) y detectar regresiones.
- acceptance:
  - Existe un benchmark reproducible que compara `amail-md` vs `emailmd`.
  - Mide al menos tiempo de renderizado/conversión para casos representativos.
  - Los resultados quedan documentados (cómo correrlo y salida esperada).
- open questions:
  - ¿Qué casos de prueba (tamaño/complejidad del Markdown) y qué métricas exactas (tiempo medio, p95, memoria)?

---

## US-009 — Formatter, renombre a comrak y diagramas generalizados

- status: done
- value: los usuarios/agentes pueden normalizar el formato de sus correos Markdown de forma consistente antes de validarlos/enviarlos.
- acceptance:
  - Existe un formatter para el Markdown soportado por la librería.
  - Se puede usar desde la API de la librería (sin depender del CLI).
  - El CLI puede exponer el formatter como comando opcional.
  - El formateo no cambia el significado del contenido.
  - El wheel y el módulo se nombran por su motor (`amail-md-comrak` / `amail_md_comrak`), no por ser una extensión compilada; `AMAIL_PARSER` acepta `auto`, `comrak` y `markdown-it`.
  - Los diagramas describen un único rol de parser (comrak por defecto, markdown-it-py como fallback) y reflejan las relaciones reales de los componentes.
- open questions:
  - Ninguna (resueltas: reglas estructurales + inline; motor block-aware; `format_markdown` + `amail-md format`).

---

## US-010 — Soporte completo de Markdown + elementos personalizados

- status: done
- value: `amail-md` cubre todo el Markdown que un autor espera y los elementos propios de email, con renderizado profesional y eficiente.
- acceptance:
  - Tablas GFM end-to-end (headers, filas, alineación, email-safe).
  - Cobertura GFM base acordada (task lists, tachado, autolinks, footnotes, emoji).
  - Render inline real: `**bold**`, `_italic_`, `~~strike~~`, código inline y enlaces dentro de párrafos y headings.
  - Bloques de código con resaltado de sintaxis compatible email (Pygments, estilos inline).
  - Elementos personalizados existentes (botones, columnas, spacer, etc.) siguen funcionando.
  - Tests end-to-end por cada familia de elementos.
  - Fallback/warning claro cuando el resaltado opcional no esté disponible (nunca texto crudo).
- open questions:
  - Ninguna (resueltas: GFM completo; Pygments como extra `[highlight]`; Mermaid/LaTeX fuera de alcance, ver US-019).

---

## US-011 — Reutilizar el parser y propagar posiciones de origen

- status: done
- value: eliminar el coste fijo de construir `MarkdownIt` en cada llamada y quitar el último regex de `verify_markdown`, reportando línea/columna reales desde los tokens.
- acceptance:
  - `MarkdownItParser` (o el parser subyacente) se reutiliza entre llamadas; no se instancia `MarkdownIt` por correo.
  - `verify_markdown` y `markdown_to_email` usan el parser reutilizado sin cambios de comportamiento.
  - `GenericToken` y/o `EmailStructure` propagan `line`/`column` desde markdown-it (`token.map`).
  - Las reglas del linter reportan `line`/`column` reales; `verify_markdown` no usa regex ni búsqueda por substring para ubicar hallazgos.
  - Tests de posiciones (varias URLs iguales, frontmatter, inline, bloques) y de múltiples llamadas consecutivas sin contaminación.
  - Benchmark antes/después documentado; mejora objetivo ≥3x en `small`/`medium`.
  - Se documenta la decisión de concurrencia (singleton vs thread-local vs lock).
- open questions:
  - ¿Singleton global, thread-local o instancia inyectada?
  - ¿Propagar posición en `GenericToken` o solo en `EmailStructure`?
  - ¿Cómo mapear posiciones de hijos inline (links/imágenes) a línea/columna exactas?

---

## US-012 — Migrar el parser a comrak + PyO3 con soporte attrs

- status: done
- value: reemplazar `markdown-it-py` por un parser Rust (comrak) con soporte attrs, reduciendo el coste de parseo sin romper el contrato actual.
- acceptance:
  - Crate Rust con comrak + PyO3 (maturin) y módulo de extensión importable desde Python.
  - Soporte attrs (`{.button}`, variantes y `color`) implementado en Rust (pre o post-proceso del AST).
  - AST/tokens normalizados (bytes compactos o lista de nodos) expuestos a Python y consumibles por el segmenter actual.
  - Fallback configurable a `markdown-it-py` o eliminación definitiva (decisión explícita).
  - Paridad de comportamiento: CommonMark/GFM, tablas, links, imágenes, botones, listas, citas, código, headings y posiciones `line`/`column`.
  - Benchmarks parse-only y end-to-end documentados; objetivo ≥10x en parseo y ≥2x en `verify_markdown`/render.
  - CI y wheels para las plataformas soportadas.
- open questions:
  - ¿Mantener `markdown-it-py` como fallback o eliminarlo?
  - ¿AST compacto en bytes o lista de nodos Python?
  - ¿Mover segmenter/linter a Rust en esta historia o después?
  - ¿Preprocesar attrs o post-procesar el AST?
  - Requiere ADR (decisión estructural); no crear hasta aprobación del usuario.

---

## US-013 — Usar el wheel nativo por defecto

- status: done
- value: `pip install amail-md` instala el parser nativo y lo usa por defecto, manteniendo el fallback solo cuando el wheel no esté disponible.
- acceptance:
  - `amail-md-native` es dependencia por defecto del paquete (path source en desarrollo) y queda en `uv.lock`.
  - `AMAIL_PARSER=auto` usa el parser nativo cuando está instalado.
  - `uv sync` y los tests usan el wheel nativo por defecto.
  - El fallback `markdown-it` sigue funcionando de forma explícita.
  - README, stack y ADR-011 actualizados.
  - Benchmark por defecto y CI reflejan el modo nativo.
- open questions:
  - Decisión: wheel separado como dependencia (elegido) vs wheel único mixto.

---

---

## US-019 — Diagramas y fórmulas como HTML, sin imágenes

- status: done
- value: un correo puede incluir matemáticas y diagramas simples que se renderizan en todos los clientes, sin buckets, data URIs ni SVG.
- acceptance:
  - Subconjunto matemático TeX (`x^2`, `x_i`, `\frac{a}{b}`, `\sqrt{x}`, griego y operadores) renderizado con `<sup>`/`<sub>`, Unicode y tablas con estilos inline.
  - Diagramas simples (flowchart TD/LR) renderizados como grid de tablas con cajas y flechas de glifos.
  - Degradación a texto plano legible en el MIME `text/plain`.
  - Sin dependencias de Node, navegadores, imágenes o assets externos.
  - Tests end-to-end y documentación del subconjunto soportado.
- open questions:
  - Resuelto: `$...$` inline y `$$...$$` display; `\$` escapa. Subconjunto TeX de la aceptación + operadores (`\times`, `\pm`, `\le`, `\ge`, `\ne`, `\infty`, flechas, `\text{}`); sin matrices, integrales ni ecuaciones alineadas.
  - Resuelto: diagramas en fenced ```mermaid (flowchart TD/LR, nodos `A[Texto]`/`A{Decisión}`, aristas `-->`, `---`, etiquetas `|Sí|`); cadenas y ramas simples, sin subgrafos ni estilos.

## US-020 — Playground web (TypeScript vanilla) integrado con la documentación en GitHub Pages

- status: done
- value: cualquiera puede ver cómo renderiza `amail-md` sin instalar Python, y la demo y la documentación viven en un único sitio publicado en GitHub Pages; el playground es la puerta de entrada al proyecto.
- acceptance:
  - Existe `web/` con una app **TypeScript vanilla** (sin framework UI) empaquetada con Vite; `npm run build` produce el sitio estático.
  - La página principal del sitio es el playground: editor Markdown con resaltado, galería de ejemplos (newsletter, welcome, product launch, GFM showcase, transactional, blank), preview de email en desktop/móvil, pestañas HTML/text, copiar/descargar, presets de tema y modo claro/oscuro.
  - El render en vivo es la experiencia principal: el playground llama a la API pública de `playrun` (contenedor desplegado por el usuario en **GCP Cloud Run**) a través de `VITE_PLAYGROUND_API_BASE`; los errores de red/CORS se muestran de forma accionable y nunca rompen la página.
  - El sitio incluye fixtures generados con la librería real en build (`scripts/export_playground_samples.py`) como primer render y como fallback si la API no responde; CI falla si los fixtures están desactualizados.
  - `playrun` gana CORS configurable (`PLAYRUN_ALLOWED_ORIGINS`) para permitir el origen de GitHub Pages, documentado en `playrun/README.md`; el despliegue en Cloud Run se documenta (sin ejecutarlo desde el repo).
  - CI publica la imagen de `playrun` en GHCR: build sin push en pull requests, push en `main` con tags `latest` y SHA, plataforma `linux/amd64`, digest visible en el resumen del job y referencia exacta documentada en `docs/hosting.md`.
  - Un solo artefacto de GitHub Pages: playground en `/` y documentación en `/docs/`, con enlaces cruzados (Docs/GitHub en el playground; "Playground" en la nav de docs), búsqueda y navegación de docs intactas.
  - El diseño sigue la dirección visual aprobada: teal como único acento, neutros cálidos, sin morado ni degradados, **pocos elementos** y mucho aire; Inter + JetBrains Mono, grid de 8 px. Responsive de 360 a 1440 px, foco visible, contraste AA y `prefers-reduced-motion`.
  - Tests del frontend (lógica de fixtures, tema, cliente de API y navegación) y un smoke test del build; `--fast`/`--changed` del harness no se rompen.
  - Documentación actualizada: `docs/planning/structure.md`, `docs/planning/contracts.md`, `README.md`, `playrun/README.md` y la guía de despliegue del sitio.
  - Sin cambios en el runtime de la librería: Node solo se usa para construir el sitio, nunca para usarla.
- open questions:
  - Resuelto: render en vivo contra la API de `playrun` desplegada por el usuario en Cloud Run; fixtures reales como fallback y primer paint.
  - Resuelto: dirección visual teal, sobria y con menos elementos (mockups `studio` y `console`; falta elegir uno).
  - Pendiente: ¿playground en `/` y docs en `/docs/` (recomendado) o playground en `/playground/`?
  - Pendiente: ¿se acepta un ADR para "sitio estático + fixtures generados + API en vivo opcional"? (requiere aprobación explícita).

---

## US-021 — Contenedores `:::` con comrak como único parser y alineación de lenguajes

- status: done
- value: los elementos propios de email que la documentación promete —`spacer`, `columns` y `column`— se renderizan de verdad, sobre un único parser (comrak) sin fallback que mantenga dos comportamientos en paralelo.
- acceptance:
  - `markdown-it-py` y `mdit-py-plugins` dejan de ser dependencias; se elimina `markdown_parser.py`, el plugin de directivas de markdown-it y `AMAIL_PARSER`.
  - `get_parser()` devuelve siempre comrak y falla con un error claro si el wheel nativo no está; el wheel pasa a ser obligatorio.
  - `::: spacer`, `::: columns` y `::: column` producen tokens `spacer`/`columns`/`column` con el contrato de ADR-014 (attrs `height`/`gap`/`width`, posiciones, celdas anidadas, fallback literal).
  - El contenido de cada columna se segmenta y renderiza de verdad (no `repr` de dataclasses), y el linter recorre los hijos de las columnas.
  - `docs/email-structure.md` y `docs/examples.md` muestran sintaxis que funciona; los lenguajes documentados coinciden con `SUPPORTED_LANGUAGES` y el linter usa la misma fuente de verdad.
  - Los ejemplos del playground usan `::: columns` y `::: spacer` reales; los fixtures se regeneran y el sitio compila.
  - ADR-015 registra la eliminación del fallback; ADR-001/011 quedan marcados como supersedidos; stack, arquitectura, contratos, C4, benchmarks, CI y README se actualizan.
  - Tests, benchmarks y CI dejan de parametrizar por parser y pasan con comrak.
- open questions:
  - Ninguna. Decisiones: comrak único + ADR-015; directivas en Rust; documentación corregida (sin `text`/`plaintext`); ADR-014 aprobado.

---

## US-022 — Generar `text/plain` real en `markdown_to_email`

- status: done
- value: el resultado cumple la promesa de "dual output": el campo `text` es un texto plano legible derivado del contenido, no una copia del Markdown de entrada.
- acceptance:
  - `markdown_to_email()["text"]` convierte encabezados, listas, enlaces, tablas, citas, código y botones a texto plano legible (sin sintaxis Markdown ni directivas `:::`).
  - Las columnas se aplanan en orden de lectura y los `spacer` no dejan artefactos.
  - Se documenta el formato exacto y se cubre con tests end-to-end.
  - README, contracts y api-reference dejan de prometer un comportamiento que no existe (o lo describen correctamente).
- open questions:
  - Resuelto: 72 columnas; enlaces `texto (URL)`; tablas con tabuladores; columnas aplanadas en orden de lectura; determinista byte a byte.

---

## US-023 — Eliminar el módulo de diagramas y conservar solo matemáticas

- status: done
- value: el producto se queda con lo que se ve bien y se mantiene: fórmulas HTML-only; los diagramas Mermaid dejan de añadir superficie frágil, tests y documentación.
- acceptance:
  - Se eliminan `Diagram`, `core/services/diagram/`, el nodo MJML, el renderer de texto plano, el dispatch de fences `mermaid` y los re-exports públicos.
  - Un fence ```mermaid vuelve a comportarse como código normal (sin token `Diagram`, sin warning especial).
  - Matemáticas (`$...$`, `$$...$$`, `MathBlock`) siguen intactas y con sus tests.
  - `docs/math-and-diagrams.md` pasa a `docs/math.md` (nav "Math"); ADR-018 supersede la parte de diagramas de ADR-017; se limpian contracts, email-structure, examples y README.
  - El sample `math-diagrams` pasa a `math` solo con fórmulas; el fixture se regenera y el playground mantiene 7 samples.
  - Tests de diagramas eliminados; test nuevo de que ```mermaid es código normal.
- open questions:
  - Ninguna: eliminar por completo, conservar math.

---

## US-024 — Galería de al menos 5 tipos de correo con paletas distintas

- status: awaiting-approval
- value: el playground demuestra de un vistazo que amail-md sirve para correos reales distintos, no para una sola plantilla con el mismo color.
- acceptance:
  - Al menos 5 utilidades reales con **estructuras distintas**: account activation, banking code, invoice, bank statement y password reset; más newsletter, event invite y product launch. Paletas y fuentes distintas.
  - Los samples técnicos (GFM y Math) se mantienen como referencia neutra.
  - Cada sample tiene contenido propio y presentable, sin warnings, con enlaces absolutos https.
  - El fixture se regenera; tests verifican el número de samples y que hay ≥5 acentos distintos; web tests/build/link check verdes.
  - El playground muestra una tira visible de ejemplos con punto de paleta; no existe una página ni un módulo aparte de galería.
  - Las plantillas utilitarias no comparten layout: activation centrada, banking code con bloque de código oscuro, invoice con tablas y totales, bank statement con resumen y movimientos.
  - Las imágenes viven en `web/public/images/`, se sirven con `resources-origin` y tienen alt; cada correo usa una pareja tipográfica distinta.
  - Capturas de al menos 3 ejemplos con paletas diferentes.
- open questions:
  - Resuelto: 6 tipos (newsletter, welcome, product launch, transactional, event invite, password reset) + GFM y Math técnicos.
  - Resuelto: paletas teal, ámbar, coral, azul, burdeos y lima; fondos crema/azul hielo/arena/blanco/marfil/piedra.

---

## US-025 — Tema v2: tokens y restyle de los elementos existentes

- status: awaiting-approval
- value: un correo generado por amail-md se ve diseñado por defecto, sin CSS propio; el tema compite visualmente con emailmd y es configurable.
- acceptance:
  - El tema expone tokens de superficie, texto, borde, espaciado, escala tipográfica, tablas, citas, botones, divisores e imágenes.
  - Default **blanco minimal**: fondo blanco, tarjeta de contenido con borde suave y padding, texto 16px/1.6, titulares con escala y márgenes, tablas con cabecera/bordes, citas tipo callout, divisores de 1px y botones con texto de contraste.
  - Los nodos MJML leen el tema resuelto (sin estado global filtrado); frontmatter documentado y tests por elemento.
  - Los samples actuales se re-renderizan con el tema v2 sin perder sus paletas/tipografías; capturas actualizadas.
  - Sin dependencias nuevas, sin cambios de parser y sin ADR (decisión del usuario): contratos + docs.
- open questions:
  - Ninguna: alcance completo aprobado, default blanco minimal, sin ADR.

---

## US-026 — Contenedores `card` y `callout`

- status: active
- value: los correos pueden tener bloques con fondo, borde y jerarquía visual (tarjetas y avisos) sin HTML propio.
- acceptance:
  - `::: card` y `::: callout info|success|warning|error` con Markdown anidado, renderizados como tablas email-safe con fondo/borde/padding del tema.
  - Parser comrak + modelo + nodo MJML + texto plano + linter; tests end-to-end y docs.
  - Variantes de callout con icono/glyph y color; sin imágenes/SVG.
  - Los samples pueden usar card/callout sin warnings.
- open questions:
  - ¿Callout con título opcional (`::: callout warning "Atención"`) o solo el primer heading como título?

---

## US-027 — KPI tiles, step tracker y rating

- status: pending
- value: los correos utilitarios pueden mostrar métricas, progreso y valoraciones con componentes nativos, como emailmd.
- acceptance:
  - `::: kpis` con lista `- Label: Value` → columnas/tabla con valor grande y etiqueta.
  - `::: steps` con lista ordenada o estados → tracker con números/glyphs y estados done/current/pending.
  - `::: rating` con lista o valor 1-5 → estrellas Unicode y texto accesible.
  - Render HTML-only, theme-aware, texto plano legible, tests y docs.
- open questions:
  - Sintaxis exacta para estados de pasos y rating.

---

## US-028 — Charts y sparkline HTML

- status: pending
- value: los correos pueden mostrar datos y tendencias sin imágenes ni SVG, con degradación a texto claro.
- acceptance:
  - `::: chart` con lista `- Label: Value` → barras horizontales con tablas/estilos inline y etiquetas.
  - `::: sparkline` con lista de valores → tendencia con glyphs/tablas, sin imágenes.
  - Escalas deterministas, valores negativos/cero, accesibilidad y texto plano.
  - Parser, modelos, MJML, plaintext, tests y docs.
- open questions:
  - ¿Escala absoluta vs normalizada y límite de puntos?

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
