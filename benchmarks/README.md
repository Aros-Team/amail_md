# Benchmarks: amail-md vs emailmd

Reproducible comparison between the Python `amail-md` pipeline and the Node
`emailmd` package. Both take the same Markdown source and return an email HTML
document; the benchmark measures the end-to-end conversion time only.

`emailmd` is not a Python library. It is installed from npm into this directory
and runs in a separate Node process. The runner executes both benchmark scripts,
parses their JSON output, and prints a comparison table.

## Requirements

- Python 3.13 and `uv` (for `amail-md`).
- Node.js and npm (for `emailmd`).
- The repository dependencies are already installed (`uv sync`).

## How to reproduce

```bash
cd benchmarks
npm install
cd ..
uv run python benchmarks/run_benchmarks.py
```

The runner prints the runtime versions, a comparison table, and the HTML length
per case. Options:

```bash
# Measure only one case, with shorter loops
uv run python benchmarks/run_benchmarks.py --cases small --warmup 5 --runs 50
```

Run one side in isolation when debugging:

```bash
uv run python benchmarks/bench_amail.py --warmup 10 --runs 100
node benchmarks/bench_emailmd.mjs --warmup 10 --runs 100
```

Both scripts print a JSON array on stdout. Each element has `tool`,
`toolVersion`, `runtime`, `case`, `warmup`, `runs`, `meanMs`, `p95Ms`,
`opsPerSec`, and `htmlLength`.

## Cases

Cases are static Markdown files under `cases/`:

| Case | File | Content |
|---|---|---|
| `small` | `cases/small.md` | One heading and one paragraph with inline bold and a link. |
| `medium` | `cases/medium.md` | Newsletter with three headings, a bullet list, an image, a button, and a blockquote. |
| `large` | `cases/large.md` | About 20 repeated sections, each with a heading, paragraph, list, image, quote, and button (282 lines, ~10 KB). |

The same files feed both tools, so the input is identical. No frontmatter or
tool-specific configuration is used.

## Metrics

For each case, each tool runs a warmup loop and then a measured loop in the same
process:

- **meanMs** — arithmetic mean of the per-run wall-clock durations.
- **p95Ms** — nearest-rank 95th percentile of the per-run durations.
- **opsPerSec** — measured runs divided by total measured seconds.
- **htmlLength** — length of the returned `html` string in characters (Python
  `len` / JavaScript `String.length`), not bytes.
- **Ratio** — `emailmd` mean divided by `amail-md` mean. A value above 1 means
  `amail-md` was faster on that run.

Defaults: 10 warmup runs and 100 measured runs per case. Timings use
`time.perf_counter_ns()` in Python and `process.hrtime.bigint()` in Node. The
Markdown source is read once before the timed loop, so file I/O is excluded.

## Reference results

Captured on 2026-12-04 with `uv run python benchmarks/run_benchmarks.py`
(default 10 warmup / 100 measured runs):

- `amail-md` 0.2.1 on Python 3.13.13
- `emailmd` 0.13.3 on Node v24.13.1
- Linux 7.3.6 x86_64, Intel Core i5-8365U, 8 CPUs

| Case | amail-md mean | amail-md p95 | amail-md ops/s | emailmd mean | emailmd p95 | emailmd ops/s | Ratio |
|---|---|---|---|---|---|---|---|
| small | 0.382 ms | 0.401 ms | 2617.0 | 1.224 ms | 1.556 ms | 816.9 | 3.20x |
| medium | 0.857 ms | 1.160 ms | 1167.5 | 2.959 ms | 3.788 ms | 337.9 | 3.46x |
| large | 8.775 ms | 9.921 ms | 114.0 | 30.464 ms | 40.610 ms | 32.8 | 3.47x |

| Case | amail-md HTML length | emailmd HTML length |
|---|---|---|
| small | 3432 chars | 6711 chars |
| medium | 6679 chars | 16493 chars |
| large | 50641 chars | 196825 chars |

These numbers are a point-in-time snapshot. Warmup, CPU frequency scaling,
background load, and the Node/Python versions all affect them; rerun the command
on the target machine instead of treating them as a hard guarantee. The two
libraries also emit different HTML sizes, so compare throughput as end-to-end
conversion cost rather than as identical output.
