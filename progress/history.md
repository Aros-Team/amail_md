# Session History

> Append-only log of completed sessions/activities.

---

## Session: Architecture Definition (2026-09-14)

### Summary
Defined complete project architecture patterns, folder structure, and design decisions.

### Activities Completed
- **CLI (typer)**: Docs + tests created (RED phase)
- **Linter (verify_markdown)**: Docs + tests created (RED phase)
- **Architecture**: Full architecture documented

### Key Decisions
1. **3-file pattern** for EmailStructure elements (Model + Builder + MJML Node)
2. **Registry pattern** for MJML compilation (1:1 relationship)
3. **Rule Engine pattern** for linter (1:N relationship)
4. **Registry pattern** for segmenter (1:1 relationship)
5. **Generic Token** for parser independence

### ADRs Created
- ADR-007: MJML Compilation via Registry Pattern
- ADR-008: Linter Rule Engine Pattern
- ADR-009: Segmenter Registry Pattern
- ADR-010: Generic Token for Parser Independence

### Dependencies Added
- `mdit-py-plugins>=0.6.1` (attrs, container, frontmatter, tasklists)

### Diagrams Updated
- C4_Container.puml
- C4_Component.puml
- Sequence_Pipelines.puml

### Commits
- `83c56e2` — feat: define project architecture patterns

### Next Steps
- GREEN phase: Implement modules to pass tests
- Start with `core/models/email_structure/` (dataclasses)
- Then `core/services/segmenter/` (builders)
- Then `infrastructure/adapters/mjml/` (nodes)

---

## Session: EmailStructure Implementation (2026-09-15)

### Summary
Implemented all 13 EmailStructure types with full pipeline: markdown → AST → EmailStructure → MJML → HTML.

### Activities Completed
- **Tests de builders y MJML nodes**: 22 test files created (RED phase)
- **Implementar 11 tipos restantes**: All 11 types implemented in 4 batches

### Implementation Details

| Batch | Types | Status |
|-------|-------|--------|
| 1 | Paragraph, Heading, Divider, Spacer | ✅ GREEN |
| 2 | Image, Code, Link, Quote | ✅ GREEN |
| 3 | List, Table | ✅ GREEN |
| 4 | Columns, ColumnCell | ✅ GREEN |

### Architecture Decisions
1. **Button builder** registers for `link_open` and always returns Button
2. **Link builder** provides `build_link()` but doesn't register in registry
3. **GenericToken** gained `info` field for fence tokens (language)
4. **List/Table builders** use flat child walking (matching test token structure)
5. **EmailStructure** is plain base class, not ABC (per ADR-007)

### Files Created (50 files)
- 12 dataclasses in `core/models/email_structure/`
- 12 builders in `core/services/segmenter/builders/`
- 12 MJML nodes in `infrastructure/adapters/mjml/nodes/`
- Updated `__init__.py` exports

### Verification
- 287/287 tests GREEN
- Ruff check ✅ | Ruff format ✅ | MyPy ✅
- Harness all green

### Commits
- `0abb167` — feat: add tests for 11 remaining EmailStructure types (RED phase)
- `074941e` — feat: implement all 11 remaining EmailStructure types (Activity 2)

### Key Learnings
- Test token structure uses flat children (siblings), not nested
- Button/Link share `link_open` token type — Button builder handles all
- `mrml.to_html()` returns Output object, must use `.content` attribute
- `attrs_plugin` produces `class` attribute, not `button` key

## Stage transition — planning -> development

- at: 2026-12-05T00:35:22.399739+00:00
- approved by: Jorge

## US-006 — Renderizar correctamente el contenido Markdown en el HTML de email

- at: 2026-12-05
- status: done (approved by Jorge)
- summary: Fixed content extraction in segmenter/builders. markdown-it stores text in inline child tokens, not opening token.content.
- changes:
  - `src/amail_md/core/services/segmenter/engine.py`: index-wise token consumption; inject inline content for heading/paragraph; attach inner tokens for container blocks.
  - `src/amail_md/core/services/segmenter/builders/heading.py`: docstring/behavior aligned with injected inline content.
  - `src/amail_md/core/services/segmenter/builders/paragraph.py`: docstring/behavior aligned with injected inline content.
  - `src/amail_md/core/services/segmenter/builders/table.py`: read cell text from inline token inside th/td.
  - `tests/test_content_extraction.py`: 23 tests covering all supported elements.
- evidence:
  - RED: 11 failed, 12 passed (before fix)
  - GREEN: 106 passed (targeted) / 321 passed (full suite)
  - `uv run python scripts/harness.py --activity ACT-01` green
  - `uv run python scripts/harness.py --story US-006` green + approved
- notes:
  - Table end-to-end via markdown_to_email depends on parser table extension (not enabled). Segmenter/table builder verified with markdown-it table tokens.
  - Mixed inline text + link in same paragraph remains a pre-existing model limitation.

## US-001 — Refactorizar el linter al pipeline del segmenter

- at: 2026-12-05
- status: done (approved by Jorge)
- summary: verify_markdown now strips frontmatter, parses+segments, runs the Linter over EmailStructure, and maps findings to source lines. Plain links are Link; {.button} is Button.
- changes:
  - `src/amail_md/__init__.py`: segmenter+Linter based verify_markdown, frontmatter stripping, line mapping.
  - `src/amail_md/core/services/linter/rules/relative_urls.py`: Link/Button/Image relative URL checks.
  - `src/amail_md/core/services/linter/rules/image_alt.py`: IMAGE_MISSING_ALT rule.
  - `src/amail_md/core/services/linter/rules/__init__.py`: register image_alt.
  - `src/amail_md/core/services/segmenter/builders/button.py` / `link.py`: link vs button classification (ACT-01).
  - `tests/test_linter.py`, `tests/test_link_builder.py`, `tests/test_button_builder.py`, `tests/test_segmenter_link_classification.py`: updated/added.
- evidence:
  - RED: 10 failed / 21 passed (ACT-02), 4 failed / 29 passed (ACT-01)
  - GREEN: 31 passed (linter), 33 passed (classification), full suite 343 passed
  - `--activity ACT-01` / `--activity ACT-02` green
  - `--story US-001` green + approved
- notes:
  - Button syntax unified to `{.button}`; legacy `{{button ...}}` no longer detected.

## US-002 — Configurar frontmatter de tema y exponer warnings en `markdown_to_email`

- at: 2026-12-05
- status: done (approved by Jorge)
- summary: markdown_to_email now accepts config/config_override, resolves frontmatter theme config, returns meta and lint warnings, and applies theme/resources-origin to MJML/HTML.
- changes:
  - `src/amail_md/core/models/theme.py`: Theme model + resolve_resource.
  - `src/amail_md/core/services/configurer/`: frontmatter parsing + resolve_theme.
  - `src/amail_md/__init__.py`: config precedence, meta/warnings, line remap.
  - `src/amail_md/core/orchestrator.py`: markdown_to_email_parts(source, theme) + PipelineResult.
  - `src/amail_md/infrastructure/adapters/mjml/compiler.py`: themed MJML, bold headings, hN fonts, resources-origin for images.
  - `src/amail_md/infrastructure/adapters/mjml/compiler.py`: build_mjml/compile_mjml theme support.
  - `tests/test_configurer.py`, `tests/test_markdown_to_email_config.py`: new.
- evidence:
  - RED: 17 failed (configurer), 14 failed (integration)
  - GREEN: 17 passed, 14 passed, full suite 374 passed
  - `--activity ACT-01` / `--activity ACT-02` green
  - `--story US-002` green + approved
- notes:
  - `meta` is resolved Theme as mapping; no send metadata (subject/preheader).
  - `text` remains the original source for now.

## US-003 — Completar los códigos de error faltantes del linter

- at: 2026-12-05
- status: done (approved by Jorge)
- summary: Implemented 9 missing lint codes with agreed severities and documented the full 14-code catalog/thresholds.
- changes:
  - `src/amail_md/core/services/linter/rules/`: 9 new rule modules + ACTIVE_RULES registration.
  - `docs/planning/contracts.md`: lint code catalog, severities, thresholds.
  - `tests/test_linter_codes.py`: 26 tests.
- evidence:
  - RED: 16 failed / 10 passed
  - GREEN: 26 passed; full suite 400 passed
  - `--activity ACT-01` green; `--story US-003` green + approved

## US-004 — Migrar el CLI a typer

- at: 2026-12-05
- status: done (approved by Jorge)
- summary: CLI rewritten with typer, entry point preserved, HTML default and --text, library import stays free of typer.
- changes:
  - `src/amail_md/cli.py`: typer app with lint/render commands, exit codes, output handling.
  - `pyproject.toml`, `uv.lock`: typer added to dev group.
  - `tests/test_cli.py`: typer contract + import separation tests.
- evidence:
  - RED: 3 failed / 19 passed
  - GREEN: 22 passed
  - `--activity ACT-01` green; `--story US-004` green + approved
- notes:
  - If both --text and --html are passed, --html wins (untested edge, preserved).

## US-007 — Crear playrun (API) para probar la librería

- at: 2026-12-05
- status: done (approved by Jorge)
- summary: Added a FastAPI playrun project, Docker packaging with minimal multi-stage non-root image, and GHCR publish workflow.
- changes:
  - `playrun/app.py`, `playrun/__init__.py`: FastAPI /health and /render.
  - `tests/test_playrun.py`: 8 API tests.
  - `pyproject.toml`, `uv.lock`: playrun extra + dev deps (fastapi/httpx).
  - `playrun/Dockerfile`, `playrun/.dockerignore`, root `.dockerignore`: minimal multi-stage image.
  - `playrun/README.md`: API/Docker/GHCR docs.
  - `.github/workflows/playrun.yml`: build/push ghcr.io/<owner>/amail-md-playrun.
- evidence:
  - API tests: 8 passed; full suite 414 passed.
  - Build context: 337 MB -> 592 KB / 90 files.
  - Image: 175 MB -> 167 MB; non-root uid 10001.
  - Smoke: /health 200, /render 200, empty 400.
  - `--activity ACT-01..05` green; `--story US-007` green + approved.
- notes:
  - GHCR push/workflow not exercised (no push).
  - `playrun/.dockerignore` is redundant for root-context CI (root .dockerignore authoritative).

## US-008 — Benchmark de rendimiento vs `emailmd`

- at: 2026-12-05
- status: done (approved by Jorge)
- summary: Added a reproducible end-to-end benchmark comparing amail-md and emailmd; amail-md was 3.20x–3.47x faster on the three cases.
- changes:
  - `benchmarks/`: cases, Python/Node benchmark scripts, runner, package.json/lock.
  - `benchmarks/results/2026-12-04-emailmd.md`: first-run snapshot.
  - `.gitignore`: ignore benchmarks/node_modules.
- evidence:
  - small: amail 0.382 ms vs emailmd 1.224 ms (3.20x)
  - medium: 0.857 vs 2.959 ms (3.46x)
  - large: 8.775 vs 30.464 ms (3.47x)
  - full suite 414 passed; `--activity ACT-01` green; `--story US-008` green + approved
- notes:
  - Node/emailmd side runs in a separate process; compare end-to-end conversion cost.

## US-011 — Reutilizar el parser y propagar posiciones de origen

- at: 2026-12-05
- status: done (approved by Jorge)
- summary: Reused the MarkdownIt parser per thread and propagated real line/column from token.map; verify_markdown no longer uses regex/substring line mapping.
- changes:
  - `src/amail_md/infrastructure/adapters/markdown_parser.py`: thread-local reusable parser + token.map positions.
  - `src/amail_md/core/ports/generic_token.py`, `core/models/email_structure/base.py`: line/column contract.
  - `src/amail_md/core/services/segmenter/`: stamp positions on elements.
  - `src/amail_md/core/services/linter/rules/`: rules emit real positions.
  - `src/amail_md/__init__.py`: removed `_error_needle`/`_map_line`.
  - `tests/test_markdown_parser.py`, `tests/test_verify_positions.py`.
  - `benchmarks/bench_pipeline.py`, cases, results snapshots.
- evidence:
  - verify small 1.104 -> 0.160 ms (6.9x); medium 2.341 -> 0.563 (4.2x); large 29.385 -> 8.105 (3.6x); stress 72.093 -> 20.699 (3.5x); many-errors 52.437 -> 9.973 (5.3x).
  - tests 426 passed; `--activity` and `--story` green.

## US-012 — Migrar el parser a comrak + PyO3 con soporte attrs

- at: 2026-12-05
- status: done (approved by Jorge)
- summary: Added a native comrak parser (PyO3/maturin), markdown-it-compatible token stream with attrs and positions, Python adapter/factory with fallback, CI wheel matrix, and benchmarks.
- changes:
  - `docs/adrs/011-comrak-pyo3-parser.md`: accepted ADR.
  - `crates/comrak_parser/`: comrak 1.3 + PyO3 crate (`amail_md_native`), GFM, positions, `{.button}` attrs, token stream.
  - `src/amail_md/infrastructure/adapters/comrak_parser.py`, `parser.py`: native adapter + factory (`AMAIL_PARSER`).
  - `src/amail_md/__init__.py`, `core/orchestrator.py`: use factory.
  - `.github/workflows/native-parser.yml`: cargo checks + wheels Linux/macOS/Windows.
  - `README.md`, planning stack/structure, benchmark results.
- evidence:
  - parse-only: 22.8x–83.5x faster.
  - token stream: 3.3x–11x faster.
  - end-to-end verify: 1.5x–3.1x faster.
  - Rust: 20 unit + 4 doctests; Python suite 439 passed, 2 skipped.
- notes:
  - Native parser is optional; fallback to markdown-it-py remains.
  - CI matrix not executed locally (no push).

## US-013 — Usar el wheel nativo por defecto

- at: 2026-12-05
- status: done (approved by Jorge)
- summary: Made `amail-md-native` a default dependency (local path source) so `AMAIL_PARSER=auto` uses the comrak parser out of the box, keeping markdown-it as explicit fallback; documented and re-benchmarked the default mode.
- changes:
  - `pyproject.toml`, `uv.lock`: `amail-md-native` as default dependency via local path source.
  - `src/amail_md/infrastructure/adapters/parser.py`: native default resolution in `auto`.
  - `docs/adrs/011-comrak-pyo3-parser.md`, `README.md`, `docs/planning/stack.md`: native default, fallback policy.
  - `docs/planning/architecture.md`, `docs/planning/c4/component.puml`, `docs/planning/c4/container.puml`, `docs/planning/sequences/main-flow.puml`: native-default flow.
  - `tests/test_comrak_adapter.py`, `tests/test_linter.py`: native default + fallback coverage.
  - `benchmarks/results/2026-12-05-emailmd-native-default.{md,json}`, `2026-12-05-emailmd-fallback.json`.
- evidence:
  - Native default vs emailmd: small 9.17x, medium 8.32x, large 7.73x.
  - Fallback control vs emailmd: small 4.84x, medium 4.28x, large 3.17x.
  - Native vs fallback end-to-end: 1.80x / 1.93x / 2.45x.
  - Full suite 444 passed; `--activity ACT-01` green; `--story US-013` green + approved by Jorge.
- notes:
  - Remaining Python work (segment + lint + render + compile) bounds the native gain.
  - No push; CI workflows not exercised locally.
  - Next candidate stories: US-009 (formatter), US-010 (full Markdown + custom elements).

## US-009 — Formatter, renombre a comrak y diagramas generalizados

- at: 2026-12-05
- status: done (approved by Jorge)
- summary: Added a canonical Markdown formatter (`format_markdown` + `amail-md format`), renamed the comrak wheel/module away from the misleading "native" name, and corrected/generalized the C4 and sequence diagrams.
- changes:
  - `src/amail_md/core/services/formatter/{__init__,engine,rules}.py`: block-aware formatter (frontmatter and fenced code byte-preserved, block re-emit, inline rules, tables).
  - `src/amail_md/__init__.py` (`format_markdown`, lazy import), `cli.py` (`format`: stdout, `--write`, `--check` 0/1/2, stdin).
  - `tests/test_formatter.py` (26), `tests/test_cli.py` (+6): TDD RED first, implementation without touching tests.
  - Rename: crate/dist `amail-md-comrak`, module `amail_md_comrak`, `AMAIL_PARSER=auto|comrak|markdown-it`, workflow `comrak-parser.yml`, ADR-011 + docs.
  - Diagrams: single `Markdown Parser` role with comrak/markdown-it note; linter connected to segmenter and public API; formatter topology corrected; legacy `docs/diagrams/` deleted; bundled C4 stdlib (no deprecation banner).
  - Contract in `docs/planning/contracts.md`; user docs (`api-reference`, `cli.md`, `examples`, changelog, README).
- evidence:
  - Full suite 476 passed; `AMAIL_PARSER=comrak` 17 adapter tests; Rust 20 unit + 4 doctests.
  - All activity gates green (ACT-01..09); story gate green after approval.
  - 5 diagrams render with plantuml 1.2026.10, OCR confirms no deprecation banner.
- notes:
  - Formatter is block-aware over raw Markdown (not a parser-token round-trip); documented in the contract.
  - `--write` with stdin `-` is an intentional no-op.
  - "native" wording remains only for mrml and historical rename notes.

## US-010 — Soporte completo de Markdown + elementos personalizados

- at: 2026-12-05
- status: done (approved by Jorge)
- summary: Real inline rendering, task lists, footnotes, GFM tables, optional Pygments highlighting and inline-aware linting, with parser parity between comrak and the markdown-it fallback.
- changes:
  - ADR-012 + contract: Paragraph/Heading carry email-safe inline HTML.
  - `core/services/segmenter/inline.py`: serializer (strong/em/del/code/a/br/img) with escaping and InlineRef positions.
  - `Segmenter`: task list `checked` state, footnote numbering and `Footnotes` element, mixed text+link/image paragraphs preserved.
  - Parser layer: comrak emits task/footnote tokens; markdown-it enables tasklists/footnote/table plugins and normalizes meta to attrs.
  - Tables: inline cells, alignment, row normalization, padding.
  - `infrastructure/adapters/highlight.py`: optional Pygments (`[highlight]`), inline styles, allowlist, warnings `CODE_HIGHLIGHT_UNAVAILABLE` / `CODE_HIGHLIGHT_UNSUPPORTED_LANGUAGE`.
  - Linter: rules also inspect `Paragraph`/`Heading` inline refs with real line/column.
  - Public re-export of `Footnote`/`Footnotes`/`InlineRef`; user docs and changelog.
- evidence:
  - Full suite 604 passed, 0 failures; both parsers exercised.
  - 10 activities green (ACT-01..ACT-10); story gate green after approval.
- notes:
  - Emoji shortcodes documented as not supported yet.
  - Mermaid/LaTeX moved out to US-019 (HTML-only approach).
  - User added US-020 (web playground) + mockup asset; committed separately.

## US-020 — Playground web (TypeScript vanilla) integrado con la documentación en GitHub Pages

- at: 2026-12-05
- status: done (approved by Jorge)
- summary: A TypeScript-vanilla playground is now the GitHub Pages home; it renders real amail-md output against a user-deployed Cloud Run API (fixtures as first paint/fallback), and the Zensical docs live under `/docs/` in the same artifact.
- changes:
  - `web/`: Vite + TS vanilla shell, teal design tokens, self-hosted Inter/JetBrains Mono, editor with highlighting, sandboxed email preview, HTML/text tabs, copy/download, light/dark theme.
  - `samples/` + `scripts/export_playground_samples.py`: six real-library samples and a deterministic fixture with a `--check` drift gate.
  - `playrun/app.py`: `{html,text,meta,warnings}` response, `create_app()` factory and `PLAYRUN_ALLOWED_ORIGINS` CORS.
  - `web/src/api/`: browser client with timeout/abort and typed errors.
  - `zensical.toml` + `docs/stylesheets/extra.css`: docs at `/docs/` with the teal palette and a Playground entry.
  - `.github/workflows/docs.yml`: single Pages artifact (web then docs, link check, sample drift check).
  - `.github/workflows/playrun.yml`: PR build-only, main push of `ghcr.io/aros-team/amail-md-playrun` (`latest` + SHA, `linux/amd64`, digest summary).
  - ADR-013, `docs/hosting.md`, README/playrun/web docs.
- evidence:
  - 634 pytest passed; 99 Vitest passed; `npm run typecheck` clean.
  - Zensical strict build: 39 pages, 0 broken links; both `/` and `/docs/` served 200 from the built artifact.
  - Final captures: `progress/assets/us-020-final-playground.png`, `us-020-final-docs.png`.
- notes:
  - Deployment is user-owned: Cloud Run image from GHCR and `VITE_PLAYGROUND_API_BASE` at site build.
  - US-021 records a real gap found while building samples: documented `::: spacer` / `::: columns` are not emitted by either parser.
  - Local commits only; not pushed at the user's request.

## US-021 — Contenedores `:::` con comrak como único parser y alineación de lenguajes

- at: 2026-12-05
- status: done (approved by Jorge)
- summary: Email directive containers now parse and render on the Rust comrak parser, which is the only parser: markdown-it, its adapter and `AMAIL_PARSER` were removed. Columns render their real content and the linter reaches nested cells.
- changes:
  - `crates/comrak_parser/src/parser.rs`: top-level, fence-safe `:::` scanner for `spacer`, `columns` and `column`, with attrs, 1-based positions, same-length nesting and whole-block literal fallback.
  - `segmenter/builders/columns.py` + `engine.py`: recursive cell segmentation; columns are self-contained.
  - `mjml/nodes/columns.py`: real child rendering through the registry, width and half-gap padding.
  - Linter: shared element walk reaches column children; `core/services/languages.py` is the single allowlist for highlighting and linting.
  - Parser removal: `markdown_parser.py` deleted, `pyproject.toml`/`uv.lock` drop `markdown-it-py` and `mdit-py-plugins`, ADR-015 + superseded ADR-001/011, stack/architecture/C4/README/benchmarks/CI updated.
  - Samples: `gfm-showcase` and `product-launch` use real columns/spacer; fixture regenerated.
- evidence:
  - 663 pytest passed; 37 Rust tests + 5 doctests; cargo clippy clean; 99 Vitest; site build 41 pages and 0 broken links.
  - Captures: `progress/assets/us-021-final-newsletter.png`, `us-021-final-columns.png`.
- notes:
  - `markdown-it-py` only remains as a transitive dev-tool dependency of `rich`, never imported by the library.
  - `markdown_to_email()["text"]` still returns the Markdown source; tracked as US-022.

## US-022 — Generar `text/plain` real en `markdown_to_email`

- at: 2026-12-05
- status: done (approved by Jorge)
- summary: `markdown_to_email()["text"]` and `amail-md render --text` now return rendered plaintext from the typed email structure, not the Markdown source.
- changes:
  - `core/services/plaintext/` (engine, inline HTML parser, per-element nodes, 72-col wrapping).
  - Public API wiring + CLI help/docs; ADR-016 and contracts/examples/README.
  - Playground fixture regenerated; Text tab shows the real plaintext.
  - Tests: element coverage, links/autolinks, tabs, columns flattening, footnotes, determinism, no tags/Markdown, CLI, exporter, playrun.
- evidence:
  - 730 pytest passed; 99 Vitest; fixture 60,762 bytes; exporter `--check` stable.
  - Site build 42 pages, 0 broken links.
  - Capture: `progress/assets/us-022-final-plaintext.png`.
- notes:
  - 72 columns; links `text (URL)`; tab-separated tables; flattened columns; code indented 4 spaces; frontmatter excluded.

## US-019 — Diagramas y fórmulas como HTML, sin imágenes

- at: 2026-12-05
- status: done (approved by Jorge)
- summary: Emails can include a documented TeX subset and simple Mermaid flowcharts rendered entirely as email-safe HTML, with readable plaintext degradation and no images/SVG/external assets.
- changes:
  - `core/services/math/`: TeX subset parser, inline/display HTML renderer and plaintext (`x²`, `a/b`, `√x`); `$...$`/`$$...$$` with `\$` escaping and currency guards.
  - `MathBlock` element + MJML node; inline `span.math[data-tex]` inside paragraphs/headings.
  - `core/services/diagram/`: Mermaid flowchart TD/LR parser, tree-grid tables (boxes, `◇` decisions, labelled arrows) and edge-list fallback; invalid input falls back to plain Code.
  - `Diagram` element + MJML node + plaintext edge lines; public re-export of `Diagram` and `MathBlock`.
  - ADR-017, `docs/math-and-diagrams.md`, contracts/email-structure/examples/README.
  - New `math-diagrams` playground sample; fixture regenerated.
- evidence:
  - 831 pytest passed; 99 Vitest; 44 docs pages, 0 broken links; fixture 71,760 bytes deterministic.
  - Capture: `progress/assets/us-019-final-math-diagrams.png`.
- notes:
  - Math/diagrams render with tables, `<sup>/<sub>` and Unicode; some clients may simplify nested fraction tables.
  - No images, SVG, MathML, data URIs or external renderers.

## US-023 — Eliminar el módulo de diagramas y conservar solo matemáticas

- at: 2026-12-07
- status: done (approved by Jorge)
- summary: The HTML Mermaid diagram subsystem was removed; HTML math remains. A ```mermaid fence is now an ordinary code block with the standard unsupported-language warnings.
- changes:
  - Deleted the `Diagram` model, `core/services/diagram/`, MJML node, plaintext renderer, fence dispatch and public exports.
  - ADR-018 + ADR-017 superseded notes; guide renamed `math-and-diagrams.md` → `math.md`; contracts/email-structure/examples/README/nav cleaned.
  - Playground sample `math-diagrams` → `math` (formulas only); exporter, tests and fixture updated.
- evidence:
  - 801 pytest passed; 99 Vitest; 7 samples; 45 docs pages, 0 broken links; fixture deterministic (69,110 bytes).
- notes:
  - The README still contains a GitHub-rendered Mermaid sequence diagram in "How It Works"; it documents the architecture, not a library feature.

## US-026 — Contenedores `card` y `callout`

- at: 2026-12-07
- status: done (approved by Jorge)
- summary: Card and callout blocks render as email-safe sections with theme surfaces, padding, radii and semantic colors; the bank emails use them and adopt a cohesive type scale/spacing.
- changes:
  - Rust scanner emits atomic `card`/`callout` tokens; models, recursive builders, section-level MJML, plaintext prefixes and linter recursion.
  - Theme v2 cohesion: 17px/1.65 body, 30/24/20 headings, card_padding 24, table cells 12x14, accent-derived info callout.
  - Northstar Bank brand: transparent wordmark, professional bank structure, cards/callouts, footer.
- evidence:
  - 967 pytest; 105 Vitest; 45 pages, 0 broken links.
  - Captures: `progress/assets/us-026-bank-code.png`, `us-026-bank-statement.png`, before/after.
- notes:
  - User still wants a bigger visual leap; KPI/steps/rating and charts are next.

## US-027 — KPI tiles, step tracker y rating

- at: 2026-12-08
- status: done (approved by Jorge)
- summary: Data components render from simple `:::` lists: KPI tiles, a step tracker with done/current/pending states, and a 1–5 star rating.
- changes:
  - Rust scanner tokens `kpis`/`steps`/`rating`; models/builders; MJML tables; plaintext; List fallback for invalid bodies.
  - Statement uses 3 KPI tiles (24px nowrap values), activation uses steps, product launch uses a 5-star rating.
- evidence:
  - 1094 pytest; 105 Vitest; 45 pages, 0 broken links.
  - Captures: `us-027-statement-kpis.png`, `us-027-activation-steps.png`, `us-027-product-rating.png`.
- notes:
  - Charts/sparkline are next (US-028) for the dashboard-style statement.

## US-028 — Charts y sparkline HTML

- at: 2026-12-08
- status: done (approved by Jorge)
- summary: Email-safe bar charts and Unicode sparklines render from Markdown lists; the bank statement now combines KPI tiles with a spending chart, and the newsletter shows an open-rate trend.
- changes:
  - Rust scanner tokens `chart`/`sparkline`; models/builders; MJML bar tables; glyph sparkline; plaintext; List fallback.
  - Statement: 3 KPI tiles + `Spending by category` bar chart; newsletter: open-rate sparkline.
- evidence:
  - 1197 pytest; 105 Vitest; 45 pages, 0 broken links.
  - Capture: `progress/assets/us-028-statement-chart.png`, `us-028-newsletter-sparkline.png`.
- notes:
  - HTML-only charts; no images/SVG/canvas.

## US-024 — Galería de tipos de correo con paletas y estructuras distintas

- at: 2026-12-08
- status: done (approved by Jorge)
- summary: The playground now showcases 10 samples (8 email types + GFM + Math) with their own palettes, typography, imagery and layouts, using the component system built in US-025–US-028.
- changes:
  - Visible examples strip with palette dots; self-hosted images under `web/public/images/`.
  - Utility layouts: account activation, banking code (Northstar Bank), invoice, bank statement (KPI tiles + spending chart), password reset.
  - Marketing: newsletter (sparkline), event invite, product launch (rating).
  - Cards/callouts, KPI tiles, steps, ratings, charts and sparklines across samples.
- evidence:
  - 1197 pytest; 105 Vitest; 45 pages, 0 broken links.
  - Final captures: `progress/assets/us-028-statement-chart.png`, `us-027-statement-kpis.png`, `us-028-newsletter-sparkline.png`.
- notes:
  - All work is local; no push. The gallery is a static playground; live rendering still needs Cloud Run + VITE_PLAYGROUND_API_BASE.

## US-025 — Tema v2: tokens y restyle de los elementos existentes

- at: 2026-12-08
- status: done (approved by Jorge)
- summary: Default white-minimal theme with a coherent surface/text/border/spacing/type scale; every existing element reads the resolved theme and the samples keep their own palettes on top.
- changes:
  - Theme tokens and defaults: white body/card, `#111827` text, teal accent, 17px/1.65 body, 30/24/20/18/17/17 headings, 12px content radius, 10px box radius, `card_padding` 24 separate from `content_padding` 32.
  - Nodes (headings, text, tables, quotes, buttons, dividers, images, cards, callouts) consume the theme via the theme context; no global state.
  - Samples re-rendered with v2, keeping their own palettes/typography.
  - No new dependencies, no parser changes and no ADR (user decision): contracts + docs are the record.
- evidence:
  - 1197 pytest; 105 Vitest; 45 docs pages, 0 broken links.
  - Captures: `progress/assets/us-028-statement-chart.png`, `us-027-activation-steps.png`.
- notes:
  - US-026–US-028 built cards/callouts, data components and charts on top of this theme.
