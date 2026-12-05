# Pipeline benchmark

- Generated: 2026-12-05T04:23:55+00:00
- Tool: amail-md 0.2.1 (python 3.13.13)
- Platform: Linux-7.3.6-300.fc45.x86_64-x86_64-with-glibc2.44
- Warmup: 10 runs; measured: 100 runs per case and operation

| Case | verify mean | verify p95 | verify ops/s | convert mean | convert p95 | convert ops/s |
|---|---|---|---|---|---|---|
| small | 0.160 ms | 0.166 ms | 6237.3 | 0.254 ms | 0.299 ms | 3936.8 |
| medium | 0.563 ms | 0.701 ms | 1775.4 | 0.710 ms | 0.739 ms | 1408.8 |
| large | 8.105 ms | 8.683 ms | 123.4 | 8.964 ms | 10.301 ms | 111.6 |
| stress | 20.699 ms | 22.099 ms | 48.3 | 23.142 ms | 26.888 ms | 43.2 |
| many-errors | 9.973 ms | 10.878 ms | 100.3 | 11.494 ms | 12.524 ms | 87.0 |
