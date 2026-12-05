# Default benchmark: native parser vs emailmd

- Generated: 2026-12-05
- Command: `uv run python benchmarks/run_benchmarks.py --warmup 10 --runs 100`
- amail-md 0.2.1 (python 3.13.13); emailmd 0.13.3 (node v24.13.1)
- Default parser: `ComrakParser` (`amail_md_native` 0.1.0) through
  `AMAIL_PARSER=auto`, because `amail-md-native` is now a regular dependency.
- Fallback control: the same command with `AMAIL_PARSER=markdown-it`.
- Raw data: `2026-12-05-emailmd-native-default.json` (native default) and
  `2026-12-05-emailmd-fallback.json` (fallback).

All numbers are means over 100 measured runs per case after 10 warmup runs on
one Linux host, not in CI.

## Native default (`AMAIL_PARSER=auto`)

| Case | amail-md mean | amail-md p95 | amail-md ops/s | emailmd mean | emailmd p95 | emailmd ops/s | Ratio |
|---|---|---|---|---|---|---|---|
| small | 0.135 ms | 0.145 ms | 7410.8 | 1.237 ms | 1.481 ms | 808.2 | 9.17x |
| medium | 0.353 ms | 0.390 ms | 2834.5 | 2.935 ms | 3.837 ms | 340.7 | 8.32x |
| large | 3.676 ms | 3.919 ms | 272.0 | 28.436 ms | 34.479 ms | 35.2 | 7.73x |

| Case | amail-md HTML length | emailmd HTML length |
|---|---|---|
| small | 3432 chars | 6711 chars |
| medium | 6679 chars | 16493 chars |
| large | 50641 chars | 196825 chars |

## Fallback control (`AMAIL_PARSER=markdown-it`)

| Case | amail-md mean | amail-md p95 | amail-md ops/s | emailmd mean | emailmd p95 | emailmd ops/s | Ratio |
|---|---|---|---|---|---|---|---|
| small | 0.250 ms | 0.262 ms | 3997.9 | 1.209 ms | 1.551 ms | 826.8 | 4.84x |
| medium | 0.683 ms | 0.725 ms | 1463.8 | 2.924 ms | 3.652 ms | 342.0 | 4.28x |
| large | 8.948 ms | 9.928 ms | 111.8 | 28.373 ms | 33.141 ms | 35.2 | 3.17x |

## Native vs fallback (amd-md only, same host)

| Case | Native mean | Fallback mean | Speedup |
|---|---|---|---|
| small | 0.137 ms | 0.246 ms | 1.80x |
| medium | 0.357 ms | 0.688 ms | 1.93x |
| large | 3.630 ms | 8.878 ms | 2.45x |

The native default keeps the emailmd advantage at **7.7x-9.2x**, while the
markdown-it fallback sits at **3.2x-4.8x**. Against the fallback on the same
host, the native parser is **1.8x-2.5x** faster end to end (parse + segment +
lint + render + compile); the remaining Python work bounds the gain, as
reported in `2026-12-05-native-parser-final.md`.
