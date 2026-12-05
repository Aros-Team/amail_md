# Structure — amail-md

## Repository layout

```text
.
├── AGENTS.md
├── BACKLOG.md
├── activities.json              (local, gitignored)
├── .harness/
│   └── state.json               (tracked)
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
├── crates/
│   └── comrak_parser/           (standalone native parser; not wired into src)
│       ├── Cargo.toml
│       ├── pyproject.toml       (maturin)
│       ├── README.md
│       └── src/
│           ├── lib.rs           (PyO3 boundary: amail_md_native)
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
│   │       └── linter/
│   └── infrastructure/
│       └── adapters/
│           ├── markdown_parser.py
│           └── mjml/
└── tests/                       (pytest; mirrors element/feature units)
```

## Where code lives

- **Public API surface:** `src/amail_md/__init__.py` (and `cli.py` for CLI).
- **Domain models:** `src/amail_md/core/models/`.
- **Ports (protocols/interfaces):** `src/amail_md/core/ports/`.
- **Pipeline logic:** `src/amail_md/core/orchestrator.py` and `core/services/`.
- **Adapters (external libs):** `src/amail_md/infrastructure/adapters/`.
- **Native parser crate:** `crates/comrak_parser/` (standalone PyO3 crate; not
  wired into the pipeline yet).
- **Tests:** `tests/test_*.py` (pytest, flat naming by element/feature).

## Conventions

- One element type typically touches: model, segmenter builder, MJML node,
  registries, and tests for builder/node/structure.
- New behavior goes through the pipeline layers (not ad-hoc in `__init__`),
  except thin public API wiring.
- Harness scripts live in `scripts/`; they are not package runtime code.
