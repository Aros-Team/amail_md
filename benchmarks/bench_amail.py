#!/usr/bin/env python3
"""Benchmark amail-md conversion across the representative markdown cases."""

from __future__ import annotations

import argparse
import json
import math
import platform
import statistics
import sys
import time
from importlib.metadata import version
from pathlib import Path

from amail_md import markdown_to_email

CASES = ("small", "medium", "large")
CASE_DIR = Path(__file__).resolve().parent / "cases"
DEFAULT_WARMUP = 10
DEFAULT_RUNS = 100


def load_case(name: str) -> str:
    """Return the markdown source for a named benchmark case."""
    return (CASE_DIR / f"{name}.md").read_text(encoding="utf-8")


def percentile(values: list[float], fraction: float) -> float:
    """Return the nearest-rank percentile of ``values``."""
    if not values:
        raise ValueError("values must not be empty")
    ordered = sorted(values)
    rank = math.ceil(fraction * len(ordered))
    return ordered[max(0, min(len(ordered) - 1, rank - 1))]


def bench_case(name: str, source: str, warmup: int, runs: int) -> dict[str, object]:
    """Measure ``markdown_to_email`` for one case and return its metrics."""
    html = ""
    for _ in range(warmup):
        html = markdown_to_email(source)["html"]

    durations_ms: list[float] = []
    for _ in range(runs):
        start = time.perf_counter_ns()
        html = markdown_to_email(source)["html"]
        durations_ms.append((time.perf_counter_ns() - start) / 1_000_000)

    total_seconds = sum(durations_ms) / 1000
    return {
        "tool": "amail-md",
        "toolVersion": version("amail-md"),
        "runtime": f"python {platform.python_version()}",
        "case": name,
        "warmup": warmup,
        "runs": runs,
        "meanMs": statistics.fmean(durations_ms),
        "p95Ms": percentile(durations_ms, 0.95),
        "opsPerSec": runs / total_seconds,
        "htmlLength": len(html),
    }


def main() -> None:
    """Run the benchmark and print a JSON array of metrics."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--warmup", type=int, default=DEFAULT_WARMUP)
    parser.add_argument("--runs", type=int, default=DEFAULT_RUNS)
    parser.add_argument(
        "--cases",
        nargs="+",
        choices=CASES,
        default=list(CASES),
        help="Cases to measure (default: all).",
    )
    args = parser.parse_args()

    results = [
        bench_case(name, load_case(name), args.warmup, args.runs) for name in args.cases
    ]
    sys.stdout.write(json.dumps(results) + "\n")


if __name__ == "__main__":
    main()
