# Pipeline benchmark

- Generated: 2026-12-05T04:16:29+00:00
- Tool: amail-md 0.2.1 (python 3.13.13)
- Platform: Linux-7.3.6-300.fc45.x86_64-x86_64-with-glibc2.44
- Warmup: 10 runs; measured: 100 runs per case and operation

| Case | verify mean | verify p95 | verify ops/s | convert mean | convert p95 | convert ops/s |
|---|---|---|---|---|---|---|
| small | 0.188 ms | 0.197 ms | 5326.7 | 0.315 ms | 0.331 ms | 3177.0 |
| medium | 0.732 ms | 0.980 ms | 1366.0 | 1.019 ms | 1.255 ms | 980.9 |
| large | 12.955 ms | 17.413 ms | 77.2 | 14.343 ms | 19.075 ms | 69.7 |
| stress | 32.387 ms | 45.876 ms | 30.9 | 36.007 ms | 49.126 ms | 27.8 |
| many-errors | 25.169 ms | 32.751 ms | 39.7 | 46.094 ms | 75.328 ms | 21.7 |
