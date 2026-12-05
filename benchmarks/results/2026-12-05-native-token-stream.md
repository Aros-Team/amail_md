# Native parser crate benchmark

- Generated: 2026-12-05T04:52:36+00:00
- Native: amail_md_native 0.1.0 (comrak 1.3.0, PyO3 0.30.1)
- Python parser: markdown-it-py 4.3.0 via MarkdownItParser
- Runtime: python 3.13.13
- Platform: Linux-7.3.6-300.fc45.x86_64-x86_64-with-glibc2.44
- Warmup: 5 runs; measured: 30 runs per case and operation

The native extension is parse-only and is not wired into `amail_md`; the Python segmenter and linter are out of scope. `native_flat` compares parsed source positions and `native_tokens` is the direct comparison with `MarkdownItParser.parse`.

## Cases

| Case | Source | Nodes |
|---|---|---|
| small | `benchmarks/cases/small.md` | 11 |
| medium | `benchmarks/cases/medium.md` | 37 |
| large | `benchmarks/cases/large.md` | 603 |
| stress | `benchmarks/cases/stress.md` | 1503 |
| many-errors | `benchmarks/cases/many-errors.md` | 673 |
| gfm | `/tmp/lint-bench-cases/gfm.md` | 46 |

## Python vs native (flat bytes)

| Case | Python mean | Python p95 | Python ops/s | Native mean | Native p95 | Native ops/s | Speedup |
|---|---|---|---|---|---|---|---|
| small | 0.183 ms | 0.257 ms | 5450.1 | 0.006 ms | 0.006 ms | 171637.5 | 31.5x |
| medium | 0.580 ms | 0.845 ms | 1723.1 | 0.010 ms | 0.010 ms | 103017.4 | 59.8x |
| large | 9.991 ms | 12.869 ms | 100.1 | 0.163 ms | 0.171 ms | 6117.8 | 61.1x |
| stress | 24.350 ms | 32.197 ms | 41.1 | 0.419 ms | 0.448 ms | 2388.2 | 58.2x |
| many-errors | 11.287 ms | 12.022 ms | 88.6 | 0.222 ms | 0.243 ms | 4494.7 | 50.7x |
| gfm | 0.377 ms | 0.398 ms | 2652.2 | 0.016 ms | 0.018 ms | 62438.0 | 23.5x |

## Python vs native (token stream)

| Case | Python mean | Python p95 | Native mean | Native p95 | Speedup | Top-level tokens | Total tokens |
|---|---|---|---|---|---|---|---|
| small | 0.183 ms | 0.257 ms | 0.017 ms | 0.018 ms | 11.0x | 6 | 16 |
| medium | 0.580 ms | 0.845 ms | 0.076 ms | 0.086 ms | 7.6x | 46 | 64 |
| large | 9.991 ms | 12.869 ms | 2.052 ms | 3.403 ms | 4.9x | 683 | 1044 |
| stress | 24.350 ms | 32.197 ms | 3.664 ms | 4.059 ms | 6.6x | 903 | 2204 |
| many-errors | 11.287 ms | 12.022 ms | 1.830 ms | 2.014 ms | 6.2x | 623 | 1124 |
| gfm | 0.377 ms | 0.398 ms | 0.114 ms | 0.129 ms | 3.3x | 64 | 86 |

## Native operations

| Case | parse_count mean | parse_positions mean | parse_flat mean | parse_tokens mean |
|---|---|---|---|---|
| small | 0.003 ms | 0.003 ms | 0.006 ms | 0.017 ms |
| medium | 0.009 ms | 0.011 ms | 0.010 ms | 0.076 ms |
| large | 0.169 ms | 0.201 ms | 0.163 ms | 2.052 ms |
| stress | 0.406 ms | 0.486 ms | 0.419 ms | 3.664 ms |
| many-errors | 0.216 ms | 0.256 ms | 0.222 ms | 1.830 ms |
| gfm | 0.015 ms | 0.019 ms | 0.016 ms | 0.114 ms |

The benchmark validates before timing that `parse_count == len(parse_positions)` and `len(parse_flat) == 16 * parse_count` for every case, and that every `parse_tokens` token has the documented keys.
