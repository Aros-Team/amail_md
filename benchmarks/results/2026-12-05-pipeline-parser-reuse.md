# Parser reuse: before/after pipeline benchmark

- Baseline: benchmarks/results/2026-12-05-pipeline-baseline.json
- After: benchmarks/results/2026-12-05-pipeline-parser-reuse.json
- Tool: amail-md 0.2.1 (python 3.13.13)
- Warmup: 10 runs; measured: 100 runs per case and operation
- Change: one lazily configured MarkdownIt per thread instead of one per adapter call.

## verify_markdown

| Case | Before mean | Before p95 | Before ops/s | After mean | After p95 | After ops/s | Mean speedup |
|---|---|---|---|---|---|---|---|
| small | 1.104 ms | 1.134 ms | 906.1 | 0.188 ms | 0.197 ms | 5326.7 | 5.9x |
| medium | 2.341 ms | 2.423 ms | 427.2 | 0.732 ms | 0.980 ms | 1366.0 | 3.2x |
| large | 29.385 ms | 33.525 ms | 34.0 | 12.955 ms | 17.413 ms | 77.2 | 2.3x |
| stress | 72.093 ms | 107.441 ms | 13.9 | 32.387 ms | 45.876 ms | 30.9 | 2.2x |
| many-errors | 52.437 ms | 62.791 ms | 19.1 | 25.169 ms | 32.751 ms | 39.7 | 2.1x |

## markdown_to_email

| Case | Before mean | Before p95 | Before ops/s | After mean | After p95 | After ops/s | Mean speedup |
|---|---|---|---|---|---|---|---|
| small | 1.435 ms | 1.511 ms | 696.6 | 0.315 ms | 0.331 ms | 3177.0 | 4.6x |
| medium | 3.156 ms | 5.271 ms | 316.9 | 1.019 ms | 1.255 ms | 980.9 | 3.1x |
| large | 32.832 ms | 42.897 ms | 30.5 | 14.343 ms | 19.075 ms | 69.7 | 2.3x |
| stress | 59.634 ms | 88.399 ms | 16.8 | 36.007 ms | 49.126 ms | 27.8 | 1.7x |
| many-errors | 57.875 ms | 71.408 ms | 17.3 | 46.094 ms | 75.328 ms | 21.7 | 1.3x |
