# Native parser: end-to-end and parse-only results

- Generated: 2026-12-05 (summary of ACT-03 measurements)
- Native: `amail_md_native` 0.1.0 (comrak 1.3.0, PyO3 0.30.1)
- Fallback: markdown-it-py 4.3.0 via `MarkdownItParser`
- Runtime: Python 3.13.13, Linux x86_64 (glibc 2.44)
- Sources: `2026-12-05-pipeline-native-adapter.md`,
  `2026-12-05-native-token-stream.md`

All numbers below are copied from the linked result reports; they were measured
on one Linux host, not in CI. `verify_markdown` and the parse comparisons use
the same cases and the same host, but answer different questions:

- **End-to-end** swaps only the parser adapter inside `verify_markdown` (parse +
  Python segmenter + lint), so it includes the Python work that stays unchanged.
- **Parse-only** compares `MarkdownItParser.parse` with the native helpers; the
  Python segmenter and linter are out of scope.
- **Token stream** compares `MarkdownItParser.parse` with `parse_tokens`, the
  exact representation the adapter consumes.

## End-to-end `verify_markdown` (parse + segment + lint)

Selection uses `AMAIL_PARSER` per call, so the fallback and native rows run the
same pipeline with only the parser adapter swapped. 10 warmup runs, 50 measured
runs per case and parser.

| Case | Fallback mean | Fallback p95 | Native mean | Native p95 | Speedup | Findings |
|---|---|---|---|---|---|---|
| small | 0.176 ms | 0.206 ms | 0.057 ms | 0.062 ms | 3.1x | 0 |
| medium | 0.572 ms | 0.664 ms | 0.207 ms | 0.232 ms | 2.8x | 0 |
| large | 9.063 ms | 11.512 ms | 3.947 ms | 6.329 ms | 2.3x | 0 |
| stress | 22.415 ms | 26.566 ms | 8.907 ms | 12.341 ms | 2.5x | 0 |
| many-errors | 11.772 ms | 16.829 ms | 4.404 ms | 4.889 ms | 2.7x | 270 |
| gfm | 0.438 ms | 0.620 ms | 0.302 ms | 0.457 ms | 1.5x | 0 |

The end-to-end gain is **1.5x-3.1x**. It is smaller than the parse-only gain
because the Python segmenter and linter still run on every call; parse-heavy
documents benefit most.

## Parse-only (flat source positions)

`native_flat` returns the same parsed source positions as the AST, packed as
`u32` records. 5 warmup runs, 30 measured runs per case and operation.

| Case | Python mean | Python p95 | Python ops/s | Native mean | Native p95 | Native ops/s | Speedup |
|---|---|---|---|---|---|---|---|
| small | 0.183 ms | 0.257 ms | 5450.1 | 0.006 ms | 0.006 ms | 171637.5 | 31.5x |
| medium | 0.580 ms | 0.845 ms | 1723.1 | 0.010 ms | 0.010 ms | 103017.4 | 59.8x |
| large | 9.991 ms | 12.869 ms | 100.1 | 0.163 ms | 0.171 ms | 6117.8 | 61.1x |
| stress | 24.350 ms | 32.197 ms | 41.1 | 0.419 ms | 0.448 ms | 2388.2 | 58.2x |
| many-errors | 11.287 ms | 12.022 ms | 88.6 | 0.222 ms | 0.243 ms | 4494.7 | 50.7x |
| gfm | 0.377 ms | 0.398 ms | 2652.2 | 0.016 ms | 0.018 ms | 62438.0 | 23.5x |

Parse-only is **23.5x-61.1x** faster.

## Token stream (direct adapter comparison)

`parse_tokens` is the representation `ComrakParser` converts into
`GenericToken`, so this is the closest parse comparison before the Python
adapter cost.

| Case | Python mean | Python p95 | Native mean | Native p95 | Speedup | Top-level tokens | Total tokens |
|---|---|---|---|---|---|---|---|
| small | 0.183 ms | 0.257 ms | 0.017 ms | 0.018 ms | 11.0x | 6 | 16 |
| medium | 0.580 ms | 0.845 ms | 0.076 ms | 0.086 ms | 7.6x | 46 | 64 |
| large | 9.991 ms | 12.869 ms | 2.052 ms | 3.403 ms | 4.9x | 683 | 1044 |
| stress | 24.350 ms | 32.197 ms | 3.664 ms | 4.059 ms | 6.6x | 903 | 2204 |
| many-errors | 11.287 ms | 12.022 ms | 1.830 ms | 2.014 ms | 6.2x | 623 | 1124 |
| gfm | 0.377 ms | 0.398 ms | 0.114 ms | 0.129 ms | 3.3x | 64 | 86 |

The token stream is **3.3x-11.0x** faster than `MarkdownItParser.parse`; the
Python adapter that builds `GenericToken` objects narrows the margin further in
the end-to-end numbers above.

## Native per-operation timings

Means from the token-stream run:

| Case | `parse_count` | `parse_positions` | `parse_flat` | `parse_tokens` |
|---|---|---|---|---|
| small | 0.003 ms | 0.003 ms | 0.006 ms | 0.017 ms |
| medium | 0.009 ms | 0.011 ms | 0.010 ms | 0.076 ms |
| large | 0.169 ms | 0.201 ms | 0.163 ms | 2.052 ms |
| stress | 0.406 ms | 0.486 ms | 0.419 ms | 3.664 ms |
| many-errors | 0.216 ms | 0.256 ms | 0.222 ms | 1.830 ms |
| gfm | 0.015 ms | 0.019 ms | 0.016 ms | 0.114 ms |

## Where these numbers come from

- `benchmarks/results/2026-12-05-pipeline-native-adapter.{json,md}` — the
  end-to-end `verify_markdown` comparison.
- `benchmarks/results/2026-12-05-native-token-stream.{json,md}` — the parse-only
  and token-stream comparisons plus native per-operation timings.
- `benchmarks/results/2026-12-05-native-parser-crate.{json,md}` — the earlier
  parse-only run (same trend: flat 22.8x-83.5x).

CI validates the Rust crate and builds platform wheels in
`.github/workflows/native-parser.yml`; it does not benchmark.
