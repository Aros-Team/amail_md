# Native parser crate benchmark (parse-only)

- Generated: 2026-12-05T04:43:49+00:00
- Native: amail_md_native 0.1.0 (comrak 1.3.0, PyO3 0.30.1)
- Python parser: markdown-it-py 4.3.0 via MarkdownItParser
- Runtime: python 3.13.13
- Platform: Linux-7.3.6-300.fc45.x86_64-x86_64-with-glibc2.44
- Warmup: 5 runs; measured: 30 runs per case and operation

The native extension is parse-only and is not wired into `amail_md`; the Python segmenter and linter are out of scope. `native_flat` is the closest comparison because it returns the parsed source positions.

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
| small | 0.433 ms | 0.471 ms | 2308.8 | 0.009 ms | 0.010 ms | 107787.7 | 46.7x |
| medium | 1.419 ms | 1.509 ms | 704.6 | 0.029 ms | 0.043 ms | 34041.7 | 48.3x |
| large | 20.864 ms | 27.693 ms | 47.9 | 0.543 ms | 0.566 ms | 1842.2 | 38.4x |
| stress | 84.916 ms | 123.793 ms | 11.8 | 1.583 ms | 1.885 ms | 631.5 | 53.6x |
| many-errors | 58.361 ms | 101.583 ms | 17.1 | 0.699 ms | 0.754 ms | 1431.1 | 83.5x |
| gfm | 1.085 ms | 1.145 ms | 922.0 | 0.048 ms | 0.061 ms | 21003.7 | 22.8x |

## Native operations

| Case | parse_count mean | parse_positions mean | parse_flat mean |
|---|---|---|---|
| small | 0.009 ms | 0.011 ms | 0.009 ms |
| medium | 0.029 ms | 0.034 ms | 0.029 ms |
| large | 0.592 ms | 0.659 ms | 0.543 ms |
| stress | 2.801 ms | 2.279 ms | 1.583 ms |
| many-errors | 1.396 ms | 1.238 ms | 0.699 ms |
| gfm | 0.051 ms | 0.053 ms | 0.048 ms |

The benchmark validates before timing that `parse_count == len(parse_positions)` and `len(parse_flat) == 16 * parse_count` for every case.
