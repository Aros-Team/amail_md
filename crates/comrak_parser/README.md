# comrak_parser — native Markdown parser for amail-md

Standalone PyO3 extension crate that exposes a [comrak](https://crates.io/crates/comrak)
CommonMark + GFM parse to Python. It is the native parser selected by
[ADR-011](../../docs/adrs/011-comrak-pyo3-parser.md).

> Status: standalone crate. It is **not wired into `amail_md` yet**. The Python
> segmenter and linter stay in Python; this crate only parses.

## Module contract

- Module name: `amail_md_native`
- Built with: `maturin`
- Parser: `comrak 1.3.0`
- Python: `>= 3.13`

### GFM extensions

The parser enables the GFM extensions needed by the email pipeline:

| Extension | Option |
|---|---|
| Tables | `extension.table` |
| Strikethrough | `extension.strikethrough` |
| Autolinks | `extension.autolink` |
| Task lists | `extension.tasklist` |
| Footnotes | `extension.footnotes` |

### Functions

| Python function | Returns | Meaning |
|---|---|---|
| `parse_count(text)` | `int` | Number of AST nodes. Includes the document root, so empty input returns `1`. |
| `parse_positions(text)` | `list[tuple[int, int, int, int]]` | One `(start_line, start_col, end_line, end_col)` record per AST node, in tree order. Includes the document root. |
| `parse_flat(text)` | `bytes` | The same records packed as little-endian `u32` values: `start_line, start_col, end_line, end_col` per node, 16 bytes per node. |

Source positions come from comrak's `sourcepos`; they are 1-based. comrak counts
columns in UTF-8 bytes by default, so a multi-byte character advances the column
by its byte width. The document node of empty input has the sourcepos
`1:1-0:0`, which the crate returns as `(1, 1, 0, 0)`.

`parse_positions(text)` and `parse_flat(text)` always describe the same nodes;
`len(parse_flat(text)) == 16 * len(parse_positions(text))` and
`parse_count(text) == len(parse_positions(text))`.

## Layout

```text
crates/comrak_parser/
├── Cargo.toml          # Rust crate (comrak + optional PyO3)
├── pyproject.toml      # maturin build configuration
├── README.md           # this contract
└── src/
    ├── lib.rs          # PyO3 boundary (`amail_md_native`)
    └── parser.rs       # pure parsing logic + Rust tests
```

## Build

```bash
uv venv --python 3.13 /tmp/amail-native-venv
uv pip install --python /tmp/amail-native-venv/bin/python maturin markdown-it-py mdit-py-plugins

cd crates/comrak_parser
VIRTUAL_ENV=/tmp/amail-native-venv \
  /tmp/amail-native-venv/bin/maturin develop --release
```

## Rust tests

`pyo3` is an optional dependency. The `extension-module` feature is enabled by
default for `maturin`, but it prevents `cargo test` from linking on Linux, so run
the tests without default features:

```bash
cd crates/comrak_parser
cargo test --no-default-features
```

## Benchmark

The parse-only benchmark compares the native functions with the current Python
`MarkdownItParser` on the cases under `benchmarks/cases/`. The `gfm` case is not
committed because `benchmarks/cases/` is outside this activity's scope:

```bash
cd /home/jorge/Projects/aros/amail-md
PYTHONPATH=src /tmp/amail-native-venv/bin/python benchmarks/bench_native_parser.py \
  --warmup 5 --runs 30 \
  --json-out benchmarks/results/2026-12-05-native-parser-crate.json \
  --markdown-out benchmarks/results/2026-12-05-native-parser-crate.md
```

When `benchmarks/cases/gfm.md` does not exist, the script reads
`/tmp/lint-bench-cases/gfm.md` and records that path in the report.
