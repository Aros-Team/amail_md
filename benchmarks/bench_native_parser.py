#!/usr/bin/env python3
r"""
Benchmark the native comrak parser against the Python markdown-it parser.

The native extension is parse-only and is not wired into ``amail_md`` yet, so
this script compares ``amail_md_native`` directly with ``MarkdownItParser``.
It measures the parse-only helpers and ``parse_tokens`` against
``MarkdownItParser.parse`` (the markdown-it token list).
Run it with the interpreter of the temporary venv that has the extension built:

    PYTHONPATH=src /tmp/amail-native-venv/bin/python \\
        benchmarks/bench_native_parser.py --warmup 5 --runs 30
"""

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
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from amail_md.infrastructure.adapters.markdown_parser import MarkdownItParser

try:
    import amail_md_native
except ImportError as exc:
    raise SystemExit(
        "amail_md_native is not importable. Build the crate with "
        "`VIRTUAL_ENV=/tmp/amail-native-venv "
        "/tmp/amail-native-venv/bin/maturin develop --release` inside "
        "crates/comrak_parser, then run this script with that interpreter."
    ) from exc

REPO_ROOT = Path(__file__).resolve().parent.parent
CASE_DIR = REPO_ROOT / "benchmarks" / "cases"
GFM_FALLBACK = Path("/tmp/lint-bench-cases/gfm.md")
CASES = ("small", "medium", "large", "stress", "many-errors", "gfm")
DEFAULT_WARMUP = 5
DEFAULT_RUNS = 30
NATIVE_TOOL = "amail_md_native"
PYTHON_TOOL = "markdown-it-py"

Operation = Callable[[str], object]
SizeOf = Callable[[object], int]

_PYTHON_PARSER = MarkdownItParser()


def python_parse(source: str) -> object:
    """Parse with the current Python adapter and return its token list."""
    return _PYTHON_PARSER.parse(source)


def native_count(source: str) -> object:
    """Return the native AST node count."""
    return int(amail_md_native.parse_count(source))


def native_positions(source: str) -> object:
    """Return the native position list."""
    return amail_md_native.parse_positions(source)


def native_flat(source: str) -> object:
    """Return the native little-endian position bytes."""
    return amail_md_native.parse_flat(source)


def native_tokens(source: str) -> object:
    """Return the native markdown-it-compatible token list."""
    return amail_md_native.parse_tokens(source)


def size_of_list(result: object) -> int:
    """Return the number of elements in a list result."""
    return len(result) if isinstance(result, list) else 0


def size_of_records(result: object) -> int:
    """Return the number of 16-byte records in a bytes result."""
    if isinstance(result, bytes | bytearray):
        return len(result) // 16
    return 0


def size_of_int(result: object) -> int:
    """Return an integer result as its own size."""
    return result if isinstance(result, int) else 0


OPERATIONS: dict[str, tuple[Operation, SizeOf]] = {
    "markdown_it": (python_parse, size_of_list),
    "native_count": (native_count, size_of_int),
    "native_positions": (native_positions, size_of_list),
    "native_flat": (native_flat, size_of_records),
    "native_tokens": (native_tokens, size_of_list),
}


def package_version(name: str) -> str:
    """Return an installed package version or ``unknown``."""
    try:
        return version(name)
    except PackageNotFoundError:
        return "unknown"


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


def validate_native(case: str, source: str) -> int:
    """Check the native contract for one case and return its node count."""
    nodes = int(amail_md_native.parse_count(source))
    positions = amail_md_native.parse_positions(source)
    flat = amail_md_native.parse_flat(source)
    if not nodes == len(positions) or not len(flat) == 16 * nodes:
        raise SystemExit(
            f"native contract mismatch for {case}: "
            f"count={nodes} positions={len(positions)} flat={len(flat)}"
        )
    return nodes


TOKEN_KEYS = {
    "type",
    "tag",
    "nesting",
    "content",
    "attrs",
    "info",
    "line",
    "column",
    "children",
}


def total_tokens(tokens: list[dict]) -> int:
    """Count every token, including nested inline children."""
    return sum(1 + total_tokens(token["children"]) for token in tokens)


def validate_tokens(case: str, source: str) -> int:
    """Check the native token contract for one case and return the total count."""
    tokens = amail_md_native.parse_tokens(source)
    if not isinstance(tokens, list) or not tokens:
        raise SystemExit(f"native token stream is empty for {case}")
    for token in tokens:
        missing = TOKEN_KEYS - set(token)
        if missing:
            raise SystemExit(
                f"native token contract mismatch for {case}: "
                f"missing {sorted(missing)} in {token.get('type')!r}"
            )
    return total_tokens(tokens)


def bench_operation(
    case: str,
    case_source: str,
    operation: str,
    function: Operation,
    source: str,
    warmup: int,
    runs: int,
    nodes: int,
    tool: str,
    tool_version: str,
) -> dict[str, object]:
    """Measure one operation for one case and return its metrics."""
    result: object = None
    for _ in range(warmup):
        result = function(source)

    durations_ms: list[float] = []
    for _ in range(runs):
        start = time.perf_counter_ns()
        result = function(source)
        durations_ms.append((time.perf_counter_ns() - start) / 1_000_000)

    total_seconds = sum(durations_ms) / 1000
    return {
        "tool": tool,
        "toolVersion": tool_version,
        "runtime": f"python {platform.python_version()}",
        "case": case,
        "caseSource": case_source,
        "operation": operation,
        "warmup": warmup,
        "runs": runs,
        "nodes": nodes,
        "meanMs": statistics.fmean(durations_ms),
        "p95Ms": percentile(durations_ms, 0.95),
        "opsPerSec": runs / total_seconds,
        "resultSize": OPERATIONS[operation][1](result),
    }


def index_results(
    results: list[dict[str, object]],
) -> dict[str, dict[str, dict[str, object]]]:
    """Index results by case and operation."""
    indexed: dict[str, dict[str, dict[str, object]]] = {}
    for result in results:
        case = str(result["case"])
        operation = str(result["operation"])
        indexed.setdefault(case, {})[operation] = result
    return indexed


def markdown_report(
    results: list[dict[str, object]],
    generated_at: str,
    origins: dict[str, str],
    native_version: str,
    markdown_it_version: str,
    token_totals: dict[str, int],
) -> str:
    """Build the Markdown report from the measured results."""
    indexed = index_results(results)
    first = results[0]
    lines = [
        "# Native parser crate benchmark",
        "",
        f"- Generated: {generated_at}",
        f"- Native: {NATIVE_TOOL} {native_version} " "(comrak 1.3.0, PyO3 0.30.1)",
        f"- Python parser: markdown-it-py {markdown_it_version} "
        "via MarkdownItParser",
        f"- Runtime: {first['runtime']}",
        f"- Platform: {platform.platform()}",
        f"- Warmup: {first['warmup']} runs; measured: {first['runs']} runs "
        "per case and operation",
        "",
        "The native extension is parse-only and is not wired into `amail_md`; "
        "the Python segmenter and linter are out of scope. `native_flat` "
        "compares parsed source positions and `native_tokens` is the direct "
        "comparison with `MarkdownItParser.parse`.",
        "",
        "## Cases",
        "",
        "| Case | Source | Nodes |",
        "|---|---|---|",
    ]
    for case in CASES:
        nodes = indexed[case]["markdown_it"]["nodes"]
        lines.append(f"| {case} | `{origins[case]}` | {nodes} |")

    lines.extend(
        [
            "",
            "## Python vs native (flat bytes)",
            "",
            "| Case | Python mean | Python p95 | Python ops/s "
            "| Native mean | Native p95 | Native ops/s | Speedup |",
            "|---|---|---|---|---|---|---|---|",
        ]
    )
    for case in CASES:
        operations = indexed[case]
        python = operations["markdown_it"]
        native = operations["native_flat"]
        speedup = float(python["meanMs"]) / float(native["meanMs"])
        lines.append(
            f"| {case} "
            f"| {float(python['meanMs']):.3f} ms "
            f"| {float(python['p95Ms']):.3f} ms "
            f"| {float(python['opsPerSec']):.1f} "
            f"| {float(native['meanMs']):.3f} ms "
            f"| {float(native['p95Ms']):.3f} ms "
            f"| {float(native['opsPerSec']):.1f} "
            f"| {speedup:.1f}x |"
        )

    lines.extend(
        [
            "",
            "## Python vs native (token stream)",
            "",
            "| Case | Python mean | Python p95 | Native mean | Native p95 "
            "| Speedup | Top-level tokens | Total tokens |",
            "|---|---|---|---|---|---|---|---|",
        ]
    )
    for case in CASES:
        operations = indexed[case]
        python = operations["markdown_it"]
        native = operations["native_tokens"]
        speedup = float(python["meanMs"]) / float(native["meanMs"])
        lines.append(
            f"| {case} "
            f"| {float(python['meanMs']):.3f} ms "
            f"| {float(python['p95Ms']):.3f} ms "
            f"| {float(native['meanMs']):.3f} ms "
            f"| {float(native['p95Ms']):.3f} ms "
            f"| {speedup:.1f}x "
            f"| {native['resultSize']} "
            f"| {token_totals[case]} |"
        )

    lines.extend(
        [
            "",
            "## Native operations",
            "",
            "| Case | parse_count mean | parse_positions mean | parse_flat mean "
            "| parse_tokens mean |",
            "|---|---|---|---|---|",
        ]
    )
    for case in CASES:
        operations = indexed[case]
        lines.append(
            f"| {case} "
            f"| {float(operations['native_count']['meanMs']):.3f} ms "
            f"| {float(operations['native_positions']['meanMs']):.3f} ms "
            f"| {float(operations['native_flat']['meanMs']):.3f} ms "
            f"| {float(operations['native_tokens']['meanMs']):.3f} ms |"
        )

    lines.extend(
        [
            "",
            "The benchmark validates before timing that "
            "`parse_count == len(parse_positions)` and "
            "`len(parse_flat) == 16 * parse_count` for every case, and that "
            "every `parse_tokens` token has the documented keys.",
            "",
        ]
    )
    return "\n".join(lines)


def write_text(path: str, text: str) -> None:
    """Write ``text`` to ``path``, creating parent directories."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def main() -> None:
    """Run the native parser benchmark and print or save its results."""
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
    parser.add_argument("--json-out", help="Write the raw JSON results to this path.")
    parser.add_argument(
        "--markdown-out", help="Write the Markdown report to this path."
    )
    args = parser.parse_args()

    sources = {case: load_case(case) for case in args.cases}
    origins = {case: origin for case, (_, origin) in sources.items()}
    nodes = {
        case: validate_native(case, source) for case, (source, _) in sources.items()
    }
    token_totals = {
        case: validate_tokens(case, source) for case, (source, _) in sources.items()
    }

    native_version = package_version("amail-md-native")
    markdown_it_version = package_version("markdown-it-py")
    results = [
        bench_operation(
            case,
            origins[case],
            operation,
            function,
            sources[case][0],
            args.warmup,
            args.runs,
            nodes[case],
            NATIVE_TOOL if operation.startswith("native_") else PYTHON_TOOL,
            native_version if operation.startswith("native_") else markdown_it_version,
        )
        for case in args.cases
        for operation, (function, _) in OPERATIONS.items()
    ]

    generated_at = datetime.now(UTC).isoformat(timespec="seconds")
    json_text = json.dumps(results) + "\n"
    markdown_text = markdown_report(
        results,
        generated_at,
        origins,
        native_version,
        markdown_it_version,
        token_totals,
    )

    if args.json_out:
        write_text(args.json_out, json_text)
    if args.markdown_out:
        write_text(args.markdown_out, markdown_text)
    sys.stdout.write(json_text)


if __name__ == "__main__":
    main()
