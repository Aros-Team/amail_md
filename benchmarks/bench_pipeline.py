#!/usr/bin/env python3
"""Benchmark the public pipeline: verify_markdown and markdown_to_email."""

from __future__ import annotations

import argparse
import json
import math
import platform
import statistics
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Any

from amail_md import markdown_to_email, verify_markdown

CASES = ("small", "medium", "large", "stress", "many-errors")
OPERATIONS: dict[str, Callable[[str], Any]] = {
    "verify_markdown": verify_markdown,
    "markdown_to_email": markdown_to_email,
}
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


def result_size(operation: str, result: object) -> int:
    """Return a comparable size for an operation result."""
    if operation == "markdown_to_email":
        if isinstance(result, dict):
            html = result.get("html")
            if isinstance(html, str):
                return len(html)
        return 0
    if isinstance(result, list):
        return len(result)
    return 0


def bench_operation(
    case: str,
    operation: str,
    function: Callable[[str], Any],
    source: str,
    warmup: int,
    runs: int,
) -> dict[str, object]:
    """Measure one operation for one case and return its metrics."""
    result: Any = None
    for _ in range(warmup):
        result = function(source)

    durations_ms: list[float] = []
    for _ in range(runs):
        start = time.perf_counter_ns()
        result = function(source)
        durations_ms.append((time.perf_counter_ns() - start) / 1_000_000)

    total_seconds = sum(durations_ms) / 1000
    return {
        "tool": "amail-md",
        "toolVersion": version("amail-md"),
        "runtime": f"python {platform.python_version()}",
        "case": case,
        "operation": operation,
        "warmup": warmup,
        "runs": runs,
        "meanMs": statistics.fmean(durations_ms),
        "p95Ms": percentile(durations_ms, 0.95),
        "opsPerSec": runs / total_seconds,
        "resultSize": result_size(operation, result),
    }


def markdown_report(results: list[dict[str, object]], generated_at: str) -> str:
    """Build a Markdown report with one row per case."""
    indexed: dict[str, dict[str, dict[str, object]]] = {}
    for result in results:
        case = str(result["case"])
        operation = str(result["operation"])
        indexed.setdefault(case, {})[operation] = result

    first = results[0]
    lines = [
        "# Pipeline benchmark",
        "",
        f"- Generated: {generated_at}",
        f"- Tool: {first['tool']} {first['toolVersion']} ({first['runtime']})",
        f"- Platform: {platform.platform()}",
        f"- Warmup: {first['warmup']} runs; measured: {first['runs']} runs per "
        "case and operation",
        "",
        "| Case | verify mean | verify p95 | verify ops/s "
        "| convert mean | convert p95 | convert ops/s |",
        "|---|---|---|---|---|---|---|",
    ]
    for case in CASES:
        operations = indexed.get(case, {})
        verify = operations.get("verify_markdown")
        convert = operations.get("markdown_to_email")
        if verify is None or convert is None:
            continue
        lines.append(
            f"| {case} "
            f"| {float(verify['meanMs']):.3f} ms "
            f"| {float(verify['p95Ms']):.3f} ms "
            f"| {float(verify['opsPerSec']):.1f} "
            f"| {float(convert['meanMs']):.3f} ms "
            f"| {float(convert['p95Ms']):.3f} ms "
            f"| {float(convert['opsPerSec']):.1f} |"
        )
    lines.append("")
    return "\n".join(lines)


def write_text(path: str, text: str) -> None:
    """Write ``text`` to ``path``, creating parent directories."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def main() -> None:
    """Run the pipeline benchmark and print or save its results."""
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
    parser.add_argument(
        "--operations",
        nargs="+",
        choices=tuple(OPERATIONS),
        default=list(OPERATIONS),
        help="Operations to measure (default: all).",
    )
    parser.add_argument(
        "--json-out",
        help="Write the raw JSON results to this path.",
    )
    parser.add_argument(
        "--markdown-out",
        help="Write the Markdown report to this path.",
    )
    args = parser.parse_args()

    generated_at = datetime.now(UTC).isoformat(timespec="seconds")
    results = [
        bench_operation(
            case,
            operation,
            OPERATIONS[operation],
            load_case(case),
            args.warmup,
            args.runs,
        )
        for case in args.cases
        for operation in args.operations
    ]

    json_text = json.dumps(results) + "\n"
    markdown_text = markdown_report(results, generated_at)

    if args.json_out:
        write_text(args.json_out, json_text)
    if args.markdown_out:
        write_text(args.markdown_out, markdown_text)
    sys.stdout.write(json_text)


if __name__ == "__main__":
    main()
