# Pipeline native adapter benchmark

- Generated: 2026-12-05T04:58:53+00:00
- Tool: amail-md 0.2.1 (python 3.13.13)
- Native: amail_md_native 0.1.0
- Fallback: markdown-it-py 4.3.0
- Platform: Linux-7.3.6-300.fc45.x86_64-x86_64-with-glibc2.44
- Warmup: 10 runs; measured: 50 runs per case and parser

Operation: `verify_markdown` (parse + segment + lint). Selection uses `AMAIL_PARSER` on each call, so the fallback and native rows exercise the same pipeline with only the parser adapter swapped.

| Case | Source | Fallback mean | Fallback p95 | Fallback ops/s | Native mean | Native p95 | Native ops/s | Speedup | Findings |
|---|---|---|---|---|---|---|---|---|---|
| small | `benchmarks/cases/small.md` | 0.176 ms | 0.206 ms | 5676.7 | 0.057 ms | 0.062 ms | 17539.0 | 3.1x | 0 |
| medium | `benchmarks/cases/medium.md` | 0.572 ms | 0.664 ms | 1746.8 | 0.207 ms | 0.232 ms | 4821.9 | 2.8x | 0 |
| large | `benchmarks/cases/large.md` | 9.063 ms | 11.512 ms | 110.3 | 3.947 ms | 6.329 ms | 253.4 | 2.3x | 0 |
| stress | `benchmarks/cases/stress.md` | 22.415 ms | 26.566 ms | 44.6 | 8.907 ms | 12.341 ms | 112.3 | 2.5x | 0 |
| many-errors | `benchmarks/cases/many-errors.md` | 11.772 ms | 16.829 ms | 84.9 | 4.404 ms | 4.889 ms | 227.1 | 2.7x | 270 |
| gfm | `/tmp/lint-bench-cases/gfm.md` | 0.438 ms | 0.620 ms | 2280.7 | 0.302 ms | 0.457 ms | 3314.4 | 1.5x | 0 |
