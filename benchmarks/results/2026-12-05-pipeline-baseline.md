# Pipeline benchmark

- Generated: 2026-12-05T04:15:11+00:00
- Tool: amail-md 0.2.1 (python 3.13.13)
- Platform: Linux-7.3.6-300.fc45.x86_64-x86_64-with-glibc2.44
- Warmup: 10 runs; measured: 100 runs per case and operation

| Case | verify mean | verify p95 | verify ops/s | convert mean | convert p95 | convert ops/s |
|---|---|---|---|---|---|---|
| small | 1.104 ms | 1.134 ms | 906.1 | 1.435 ms | 1.511 ms | 696.6 |
| medium | 2.341 ms | 2.423 ms | 427.2 | 3.156 ms | 5.271 ms | 316.9 |
| large | 29.385 ms | 33.525 ms | 34.0 | 32.832 ms | 42.897 ms | 30.5 |
| stress | 72.093 ms | 107.441 ms | 13.9 | 59.634 ms | 88.399 ms | 16.8 |
| many-errors | 52.437 ms | 62.791 ms | 19.1 | 57.875 ms | 71.408 ms | 17.3 |
