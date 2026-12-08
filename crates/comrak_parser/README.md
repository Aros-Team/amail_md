# comrak_parser — comrak Markdown parser for amail-md

PyO3 extension crate that exposes a [comrak](https://crates.io/crates/comrak)
CommonMark + GFM parse to Python. It is the comrak parser selected by
[ADR-011](https://github.com/Aros-Team/amail_md/blob/main/docs/adrs/011-comrak-pyo3-parser.md) and, after
[ADR-015](https://github.com/Aros-Team/amail_md/blob/main/docs/adrs/015-single-comrak-parser.md), the **only** parser used
by `amail_md`. The Python segmenter and linter stay in Python; this crate only
parses.

## Module contract

- Module name: `amail_md_comrak`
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
| `parse_tokens(text)` | `list[dict]` | markdown-it-compatible block token stream. `inline` tokens nest their inline children. |

Source positions come from comrak's `sourcepos`; they are 1-based. comrak counts
columns in UTF-8 bytes by default, so a multi-byte character advances the column
by its byte width. The document node of empty input has the sourcepos
`1:1-0:0`, which the crate returns as `(1, 1, 0, 0)`.

`parse_positions(text)` and `parse_flat(text)` always describe the same nodes;
`len(parse_flat(text)) == 16 * len(parse_positions(text))` and
`parse_count(text) == len(parse_positions(text))`.

### Token stream contract

`parse_tokens(text)` returns one `dict` per block token, in tree order. It omits
the document root, matching markdown-it. Every token has these keys:

| Key | Type | Meaning |
|---|---|---|
| `type` | `str` | markdown-it-compatible token type (`heading_open`, `inline`, `link_open`, `image`, `text`, ...). |
| `tag` | `str` | HTML tag name (`h1`, `p`, `a`, `img`, `code`, `hr`, ...), or `""` when markdown-it uses an empty tag. |
| `nesting` | `int` | `1` open, `0` self-closing, `-1` close. |
| `content` | `str` | Raw inline source, code literal, image alt text, or HTML. |
| `attrs` | `dict[str, str]` | Token attributes. Values are always strings. |
| `info` | `str` | Fence info string (language) for `fence`; ordered-list ordinal for `list_item_open`. |
| `line` | `int` | 1-based start line of the token's comrak node. |
| `column` | `int` | 1-based start column (UTF-8 bytes) of the token's comrak node. |
| `children` | `list[dict]` | Inline children, only populated on `inline` tokens. |

Block tokens mirror markdown-it ordering: `heading_open`, `inline`,
`heading_close`; `paragraph_open`, `inline`, `paragraph_close`; list
`*_list_open`, `list_item_open`, `...`, `bullet_list_close`; and so on. Inline
children use `text`, `softbreak`, `hardbreak`, `code_inline`, `em_open`/`em_close`,
`strong_open`/`strong_close`, `s_open`/`s_close`, `link_open`/`link_close`,
`image` and `html_inline`.

For `inline` tokens, `content` is the raw inline source sliced from the first to
the last inline child, so it keeps markdown markers (`**bold**`) but drops block
markers (`#`, `>`, list bullets). `line`/`column` point at the first child.
Close tokens use the comrak node end position.

### Attributes contract

comrak does not parse `attrs` on links, so the token stream post-processes the
text that follows a link. These forms are supported:

```text
[Click me](https://example.com){.button}                  -> class="button"
[Learn](https://example.com){.button-secondary}           -> class="button-secondary"
[Shop](https://example.com){.button color="#dc2626"}      -> class="button", color="#dc2626"
[Read](https://example.com){#cta .button data-kind="x"}   -> id="cta", data-kind="x", class="button"
```

The attribute block is removed from the inline children and merged into the
preceding `link_open` token's `attrs`. Classes (`.name`) are joined with spaces
into one `class` attribute appended last, matching `mdit-py-plugins`; `#id`
becomes `id`; `key=value` becomes `key: value` with surrounding quotes removed.
The `inline.content` keeps the raw attribute text, exactly like markdown-it.
If no closing `}` is present the text is left untouched.

### Directive containers (`:::`)

`parse_tokens` recognizes the email-only `spacer`, `columns`, `column`, `card`,
`callout`, `kpis`, `steps`, `rating`, `chart` and `sparkline` directives
described in `docs/email-structure.md` and the token contract in
`docs/planning/contracts.md`.
The scanner lives in this crate: there
is no Python preprocessor and no second parser. Recognition happens **before**
comrak is called: the source is split into literal Markdown segments and
directive blocks, each literal segment is parsed with the normal GFM pipeline,
and its tokens are shifted by the segment's line offset. `parse_count`,
`parse_positions` and `parse_flat` keep describing the raw comrak AST; they do
not see directives.

- **Top level only.** A directive opener must start at column 1 with at least
  three colons followed by whitespace and a name. Indented directives,
  blockquote directives and directives inside a `column`, `card`, `callout`,
  `kpis`, `steps`, `chart` or `sparkline` body stay literal.
- **Fence-safe.** A `:::` line inside a ``` or `~~~` fence is ignored. This is
  true for a fence at the document top level and for a fence inside a `column`,
  `card`, `callout`, `kpis`, `steps`, `chart` or `sparkline` body while the
  scanner looks for the container closer.
- **Same-length closers.** A block is closed by a line containing only the
  same number of colons as its opener plus optional whitespace. Cell openers
  close with their own marker length.
- **Atomic tokens.** Every directive is one token with `nesting = 0`, `tag = ""`
  and `info = ""`. A `spacer` has empty `children`; `columns` carries `column`
  children in source order; `column`, `card`, `callout`, `kpis`, `steps`,
  `chart` and `sparkline` carry the normal block tokens parsed from their body,
  in source order; `rating` has empty `children`.
- **Positions.** Directive tokens report the opener line and `column = 1`.
  Nested block tokens keep their authored lines: bodies are parsed as their own
  document and every token line is shifted by the body's line offset. Columns
  are comrak byte columns relative to the body, which equal the authored
  columns because directive bodies start at column 1.
- **Attrs.** Only authored keys reach the token: `height` for `spacer`, `gap`
  for `columns`, `width` for `column`, `variant` for `callout`, and `value` for
  `rating`. Values may be quoted or bare; matching quotes are stripped. Unknown
  keys are ignored and defaults are never injected: an unvariant `callout` token
  has `attrs = {}` and the builder applies `info`. `kpis`, `steps`, `chart` and
  `sparkline` carry no attributes.
- **Callout variants.** `callout` accepts at most one positional variant token,
  one of `info`, `success`, `warning` or `error`. The variant becomes
  `attrs["variant"]` only when authored, including the explicit `info`.
  `key=value` pairs and unknown variants make the opener malformed.
- **Card, KPI, step, chart and sparkline arguments.** `card`, `kpis`, `steps`,
  `chart` and `sparkline` take no argument; any non-whitespace text after the
  name makes the opener malformed.
- **Rating argument.** `rating` accepts exactly one positional integer token in
  `1..5`. The value becomes `attrs["value"]` as a decimal string (`"4"`); the
  parser rejects a missing, non-integer, out-of-range or extra argument instead
  of defaulting it. The body must be whitespace only.
- **KPI and step bodies.** `kpis` and `steps` bodies are parsed as ordinary block
  Markdown and carried in `children` with their authored positions. The parser
  does not validate the body shape (one plain list, one task list, item colon or
  task state); that validation belongs to the segmenter builder, which turns an
  invalid body into literal Markdown.
- **Chart and sparkline bodies.** `chart` and `sparkline` bodies are parsed as
  ordinary block Markdown and carried in `children` with their authored
  positions; one plain list is expected. Like `kpis`/`steps`, the parser does not
  validate the body (item colon, numeric or non-negative values, extra blocks);
  the builder applies that validation and falls back to the parsed body as a
  `List`.
- **Literal fallback.** Unknown names, a top-level `column`, unclosed blocks, a
  `spacer` with a non-whitespace body, malformed content at the `columns` level,
  a `rating` with a missing/invalid value or a non-whitespace body, a
  `chart`/`sparkline` with an opener argument, and a nested directive opener
  inside a `card`, `callout`, `kpis`, `steps`, `chart` or `sparkline` body
  produce no directive tokens. A nested opener makes the **whole outer
  container** literal: the block flows through the normal block parser with every
  line, interior markers included, so no content is promoted or lost.

## Layout

```text
crates/comrak_parser/
├── Cargo.toml          # Rust crate (comrak + optional PyO3)
├── pyproject.toml      # maturin build configuration
├── README.md           # this contract
└── src/
    ├── lib.rs          # PyO3 boundary (`amail_md_comrak`)
    └── parser.rs       # pure parsing logic + Rust tests
```

## Build

```bash
uv venv --python 3.13 /tmp/amail-comrak-venv
uv pip install --python /tmp/amail-comrak-venv/bin/python maturin

cd crates/comrak_parser
VIRTUAL_ENV=/tmp/amail-comrak-venv \
  /tmp/amail-comrak-venv/bin/maturin develop --release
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

The benchmark compares the comrak helpers (`parse_count`, `parse_positions`,
`parse_flat`, `parse_tokens`) with the Python `ComrakParser` adapter on the cases
under `benchmarks/cases/`. The `gfm` case is not committed because
`benchmarks/cases/` is outside this activity's scope:

```bash
cd /home/jorge/Projects/aros/amail-md
PYTHONPATH=src /tmp/amail-comrak-venv/bin/python benchmarks/bench_native_parser.py \
  --warmup 5 --runs 30 \
  --json-out benchmarks/results/2026-12-05-native-token-stream.json \
  --markdown-out benchmarks/results/2026-12-05-native-token-stream.md
```

The report has three comparisons: parse-only positions (`native_flat`), the
token stream (`native_tokens` vs `MarkdownItParser.parse`) and the per-operation
native timings. Before timing, the script validates the node/position contract
and that every token dict has the documented keys.

When `benchmarks/cases/gfm.md` does not exist, the script reads
`/tmp/lint-bench-cases/gfm.md` and records that path in the report.
