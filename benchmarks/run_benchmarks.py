#!/usr/bin/env python3
"""Run the amail-md and emailmd benchmarks and print a comparison table."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
CASES = ("small", "medium", "large")


def run_json(command: list[str], cwd: Path) -> list[dict[str, object]]:
    """Run a benchmark command and return its parsed JSON output."""
    try:
        completed = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    except FileNotFoundError as exc:
        raise SystemExit(f"command not found: {command[0]} ({exc})") from exc

    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise SystemExit(f"command failed: {' '.join(command)}\n{detail}")

    try:
        data = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"invalid JSON from {' '.join(command)}: {exc}") from exc

    if not isinstance(data, list) or not data:
        raise SystemExit(f"unexpected benchmark output from {' '.join(command)}")
    return data


def index_by_case(results: list[dict[str, object]]) -> dict[str, dict[str, object]]:
    """Index benchmark results by case name."""
    indexed: dict[str, dict[str, object]] = {}
    for result in results:
        name = str(result["case"])
        indexed[name] = result
    return indexed


def runtime_line(results: list[dict[str, object]]) -> str:
    """Describe the tool and runtime versions from a result set."""
    first = results[0]
    return f"{first['tool']} {first['toolVersion']} ({first['runtime']})"


def comparison_table(
    amail: dict[str, dict[str, object]],
    emailmd: dict[str, dict[str, object]],
) -> str:
    """Build the markdown comparison table."""
    header = (
        "| Case | amail-md mean | amail-md p95 | amail-md ops/s "
        "| emailmd mean | emailmd p95 | emailmd ops/s | Ratio |\n"
        "|---|---|---|---|---|---|---|---|\n"
    )
    rows = []
    for case in CASES:
        if case not in amail or case not in emailmd:
            continue
        left = amail[case]
        right = emailmd[case]
        ratio = float(right["meanMs"]) / float(left["meanMs"])
        rows.append(
            f"| {case} "
            f"| {float(left['meanMs']):.3f} ms "
            f"| {float(left['p95Ms']):.3f} ms "
            f"| {float(left['opsPerSec']):.1f} "
            f"| {float(right['meanMs']):.3f} ms "
            f"| {float(right['p95Ms']):.3f} ms "
            f"| {float(right['opsPerSec']):.1f} "
            f"| {ratio:.2f}x |\n"
        )
    return header + "".join(rows)


def html_lengths(
    amail: dict[str, dict[str, object]],
    emailmd: dict[str, dict[str, object]],
) -> str:
    """Build the HTML length comparison table."""
    header = "| Case | amail-md HTML length | emailmd HTML length |\n" "|---|---|---|\n"
    rows = []
    for case in CASES:
        if case not in amail or case not in emailmd:
            continue
        rows.append(
            f"| {case} "
            f"| {int(amail[case]['htmlLength'])} chars "
            f"| {int(emailmd[case]['htmlLength'])} chars |\n"
        )
    return header + "".join(rows)


def main() -> None:
    """Run both benchmarks and print the comparison."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--warmup", type=int, default=10)
    parser.add_argument("--runs", type=int, default=100)
    parser.add_argument(
        "--cases",
        nargs="+",
        choices=CASES,
        default=list(CASES),
        help="Cases to measure (default: all).",
    )
    args = parser.parse_args()
    case_args = ["--cases", *args.cases]

    amail_results = run_json(
        [
            sys.executable,
            str(HERE / "bench_amail.py"),
            "--warmup",
            str(args.warmup),
            "--runs",
            str(args.runs),
            *case_args,
        ],
        cwd=REPO_ROOT,
    )
    emailmd_results = run_json(
        [
            "node",
            str(HERE / "bench_emailmd.mjs"),
            "--warmup",
            str(args.warmup),
            "--runs",
            str(args.runs),
            *args.cases,
        ],
        cwd=HERE,
    )

    amail = index_by_case(amail_results)
    emailmd = index_by_case(emailmd_results)

    print(f"warmup: {args.warmup} runs, measured: {args.runs} runs per case")
    print(runtime_line(amail_results))
    print(runtime_line(emailmd_results))
    print()
    print(comparison_table(amail, emailmd))
    print(html_lengths(amail, emailmd))


if __name__ == "__main__":
    main()
