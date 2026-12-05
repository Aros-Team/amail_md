# Structure — amail-md

## Repository layout

```text
.
├── AGENTS.md
├── BACKLOG.md
├── activities.json              (local, gitignored)
├── .harness/
│   └── state.json               (tracked)
├── .github/
│   └── workflows/
│       └── comrak-parser.yml    (cargo + maturin wheel matrix)
├── benchmarks/
│   ├── bench_*.py
│   ├── cases/
│   └── results/                 (measured reports; tracked)
├── docs/
│   ├── planning/                (foundation; tracked)
│   │   ├── overview.md
│   │   ├── architecture.md
│   │   ├── stack.md
│   │   ├── structure.md
│   │   ├── contracts.md
│   │   ├── c4/
│   │   └── sequences/
│   ├── adrs/                    (decisiones de arquitectura; tracked)
│   ├── harness/                 (harness contract; tracked)
│   └── contributing/            (legacy/contributor notes)
├── progress/
│   ├── current.md               (local)
│   ├── history.md               (tracked)
│   └── explore/                 (tracked dir, .gitkeep)
├── scripts/
│   ├── harness.py
│   ├── harness_lib.py
│   └── build_harness.py
├── web/                          (static playground; TypeScript + Vite)
│   ├── package.json
│   ├── package-lock.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── index.html
│   ├── README.md
│   ├── src/
│   │   ├── main.ts
│   │   ├── lib/
│   │   │   ├── paths.ts          (base path + docs/repo links)
│   │   │   └── theme.ts          (light/dark resolution + persistence)
│   │   ├── shell/
│   │   │   ├── nav.ts
│   │   │   ├── hero.ts
│   │   │   └── footer.ts
│   │   ├── styles/
│   │   │   ├── tokens.css        (Studio design tokens)
│   │   │   └── app.css           (shell + layout)
│   │   └── data/                 (generated fixtures; ACT-02)
│   ├── tests/
│   │   ├── paths.test.ts
│   │   └── theme.test.ts
│   └── dist/                     (build output; gitignored)
├── crates/
│   └── comrak_parser/           (comrak parser; PyO3 compiled wheel)
│       ├── Cargo.toml
│       ├── pyproject.toml       (maturin)
│       ├── README.md
│       └── src/
│           ├── lib.rs           (PyO3 boundary: amail_md_comrak)
│           └── parser.rs        (comrak parsing logic + Rust tests)
├── src/amail_md/
│   ├── __init__.py              (public API)
│   ├── cli.py
│   ├── core/
│   │   ├── orchestrator.py
│   │   ├── ports/
│   │   ├── models/
│   │   └── services/
│   │       ├── segmenter/
│   │       ├── linter/
│   │       └── formatter/           (token-driven canonical Markdown)
│   │           ├── __init__.py
│   │           ├── engine.py
│   │           └── rules.py
│   └── infrastructure/
│       └── adapters/
│           ├── markdown_parser.py   (markdown-it fallback)
│           ├── comrak_parser.py     (comrak adapter: token dicts -> GenericToken)
│           ├── parser.py            (factory: AMAIL_PARSER selection)
│           └── mjml/
└── tests/                       (pytest; mirrors element/feature units)
    ├── test_formatter.py        (formatter rule groups, idempotency, preservation)
    └── test_cli.py              (CLI commands including `format`)
```

## Where code lives

- **Public API surface:** `src/amail_md/__init__.py` (and `cli.py` for CLI).
- **Domain models:** `src/amail_md/core/models/`.
- **Ports (protocols/interfaces):** `src/amail_md/core/ports/`.
- **Pipeline logic:** `src/amail_md/core/orchestrator.py` and `core/services/`.
- **Formatter service:** `src/amail_md/core/services/formatter/` (engine +
  rules; reuses the Parser Factory, no new dependency). Tested by
  `tests/test_formatter.py` and the CLI path in `tests/test_cli.py`.
- **Adapters (external libs):** `src/amail_md/infrastructure/adapters/`.
- **comrak parser:** `crates/comrak_parser/` builds the
  `amail_md_comrak` PyO3 extension. `infrastructure/adapters/comrak_parser.py`
  turns its token dicts into `GenericToken`; `infrastructure/adapters/parser.py`
  selects comrak or markdown-it via `AMAIL_PARSER`.
- **CI:** `.github/workflows/comrak-parser.yml` runs cargo fmt/clippy/test and
  builds platform wheels (Linux, macOS, Windows) on Python 3.13.
- **Web playground:** `web/` is a TypeScript vanilla Vite app. The playground
  is served at the site root (`/`) and the Zensical docs at `/docs/`; both are
  published as one GitHub Pages artifact. Node is only a build tool. The live
  render endpoint comes from `VITE_PLAYGROUND_API_BASE`; build-time fixtures in
  `web/src/data/` are the first paint and the outage fallback (ADR-013).
  Playground UI lives in `web/src/playground/` and the API client in
  `web/src/api/` (later activities).
- **Benchmarks:** `benchmarks/` holds the scripts, cases and tracked result
  reports.
- **Tests:** `tests/test_*.py` (pytest, flat naming by element/feature).

## Conventions

- One element type typically touches: model, segmenter builder, MJML node,
  registries, and tests for builder/node/structure.
- New behavior goes through the pipeline layers (not ad-hoc in `__init__`),
  except thin public API wiring.
- Harness scripts live in `scripts/`; they are not package runtime code.
