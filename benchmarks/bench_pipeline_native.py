#!/usr/bin/env python3
r"""
Benchmark ``verify_markdown`` end to end with the comrak parser.

comrak is the only parser (ADR-015), so this script measures the whole public
path (parse + segment + lint) once per case. Run it with an interpreter that
can import the built extension, for example::

    PYTHONPATH=src uv run python benchmarks/bench_pipeline_native.py \
        --warmup 10 --runs 50 \
        --json-out benchmarks/results/pipeline-native-adapter.json \
        --markdown-out benchmarks/results/pipeline-native-adapter.md

The ``gfm`` case falls back to ``/tmp/lint-bench-cases/gfm.md`` because it is
not stored in ``benchmarks/cases``.
"""

from __future__ import annotations

import argparse
import json
import math
import platform
import statistics
import sys
import time
import tomllib
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

from amail_md import verify_markdown
from amail_md.infrastructure.adapters import comrak_parser

REPO_ROOT = Path(__file__).resolve().parent.parent
CASE_DIR = REPO_ROOT / "benchmarks" / "cases"
GFM_FALLBACK = Path("/tmp/lint-bench-cases/gfm.md")
CASES = ("small", "medium", "large", "stress", "many-errors", "gfm")
ADAPTER = "ComrakParser"
DEFAULT_WARMUP = 10
DEFAULT_RUNS = 50


def package_version(name: str) -> str:
    """Return an installed package version or ``unknown``."""
    try:
        return version(name)
    except PackageNotFoundError:
        return "unknown"


def amail_md_version() -> str:
    """Return the installed amail-md version or the pyproject version."""
    installed = package_version("amail-md")
    if installed != "unknown":
        return installed
    pyproject = tomllib.loads(
        (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    )
    return str(pyproject["project"]["version"])


def load_case(name: str) -> tuple[str, str]:
    """Return ``(source, origin)`` for a named benchmark case."""
    local = CASE_DIR / f"{name}.md"
    if local.exists():
        return local.read_text(encoding="utf-8"), str(local.relative_to(REPO_ROOT))
    if name == "gfm" and GFM_FALLBACK.exists():
        return GFM_FALLBACK.read_text(encoding="utf-8"), str(GFM_FALLBACK)
    raise SystemExit(f"missing benchmark case: {local}")


def percentile(values: list[float], fraction: float) -> float:
    """Return the nearest-rank percentile of ``values``."""
    if not values:
        raise ValueError("values must not be empty")
    ordered = sorted(values)
    rank = math.ceil(fraction * len(ordered))
    return ordered[max(0, min(len(ordered) - 1, rank - 1))]


def bench_operation(
    case: str,
    origin: str,
    source: str,
    warmup: int,
    runs: int,
) -> dict[str, object]:
    """Measure ``verify_markdown`` for one case with the comrak parser."""
    result: Any = None
    for _ in range(warmup):
        result = verify_markdown(source)

    durations_ms: list[float] = []
    for _ in range(runs):
        start = time.perf_counter_ns()
        result = verify_markdown(source)
        durations_ms.append((time.perf_counter_ns() - start) / 1_000_000)

    total_seconds = sum(durations_ms) / 1000
    findings = len(result) if isinstance(result, list) else 0
    return {
        "tool": "amail-md",
        "toolVersion": amail_md_version(),
        "runtime": f"python {platform.python_version()}",
        "case": case,
        "caseSource": origin,
        "operation": "verify_markdown",
        "parser": "comrak",
        "adapter": ADAPTER,
        "warmup": warmup,
        "runs": runs,
        "meanMs": statistics.fmean(durations_ms),
        "p95Ms": percentile(durations_ms, 0.95),
        "opsPerSec": runs / total_seconds,
        "findings": findings,
    }


def markdown_report(
    results: list[dict[str, object]],
    generated_at: str,
    comrak_version: str,
) -> str:
    """Build the Markdown report from the measured results."""
    indexed = {str(result["case"]): result for result in results}

    first = results[0]
    lines = [
        "# Pipeline comrak adapter benchmark",
        "",
        f"- Generated: {generated_at}",
        f"- Tool: amail-md {first['toolVersion']} ({first['runtime']})",
        f"- Parser: {comrak_parser.COMRAK_MODULE_NAME} {comrak_version}",
        f"- Platform: {platform.platform()}",
        f"- Warmup: {first['warmup']} runs; measured: {first['runs']} runs per case",
        "",
        "Operation: `verify_markdown` (parse + segment + lint) through the only "
        "parser, comrak (ADR-015).",
        "",
        "| Case | Source | Mean | p95 | ops/s | Findings |",
        "|---|---|---|---|---|---|",
    ]
    for case in CASES:
        result = indexed.get(case)
        if result is None:
            continue
        lines.append(
            f"| {case} "
            f"| `{result['caseSource']}` "
            f"| {float(result['meanMs']):.3f} ms "
            f"| {float(result['p95Ms']):.3f} ms "
            f"| {float(result['opsPerSec']):.1f} "
            f"| {result['findings']} |"
        )
    lines.append("")
    return "\n".join(lines)


def write_text(path: str, text: str) -> None:
    """Write ``text`` to ``path``, creating parent directories."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def main() -> None:
    """Run the comrak pipeline benchmark and print or save results."""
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
        "--json-out",
        help="Write the raw JSON results to this path.",
    )
    parser.add_argument(
        "--markdown-out",
        help="Write the Markdown report to this path.",
    )
    args = parser.parse_args()

    if not comrak_parser.comrak_available():
        raise SystemExit(
            f"{comrak_parser.COMRAK_MODULE_NAME} is not importable. Run this "
            "script with the interpreter that has the crate built, e.g. "
            "`uv sync` or `maturin develop --release` inside "
            "crates/comrak_parser."
        )

    sources = {case: load_case(case) for case in args.cases}
    results = [
        bench_operation(
            case,
            sources[case][1],
            sources[case][0],
            args.warmup,
            args.runs,
        )
        for case in args.cases
    ]

    generated_at = datetime.now(UTC).isoformat(timespec="seconds")
    json_text = json.dumps(results) + "\n"
    markdown_text = markdown_report(
        results,
        generated_at,
        package_version("amail-md-comrak"),
    )

    if args.json_out:
        write_text(args.json_out, json_text)
    if args.markdown_out:
        write_text(args.markdown_out, markdown_text)
    sys.stdout.write(json_text)


if __name__ == "__main__":
    main()
