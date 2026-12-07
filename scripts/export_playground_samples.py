#!/usr/bin/env python3
# Copyright 2026 Aros Team
# Licensed under the Apache License, Version 2.0
"""
Export the playground Markdown samples with the real amail-md library.

Each curated file under ``samples/`` is rendered with
:func:`amail_md.markdown_to_email` and serialized into a deterministic JSON
fixture consumed by the TypeScript playground. Run without flags to rewrite the
fixture, or with ``--check`` to fail when the committed file is stale.

Usage:
    uv run python scripts/export_playground_samples.py
    uv run python scripts/export_playground_samples.py --check
    uv run python scripts/export_playground_samples.py --out /tmp/samples.json
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from amail_md import markdown_to_email

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SAMPLES_DIR = PROJECT_ROOT / "samples"
DEFAULT_OUT = PROJECT_ROOT / "web" / "src" / "data" / "samples.generated.json"
SCHEMA_VERSION = 1


@dataclass(frozen=True)
class SampleSpec:
    """Metadata for one curated playground sample."""

    id: str
    label: str
    description: str

    @property
    def filename(self) -> str:
        """Return the Markdown filename derived from the sample id."""
        return f"{self.id}.md"


SAMPLES: tuple[SampleSpec, ...] = (
    SampleSpec(
        "newsletter",
        "Newsletter",
        "A monthly product digest with a feature list, a pull quote, a "
        "metrics table and a call to action.",
    ),
    SampleSpec(
        "account-activation",
        "Account activation",
        "A single-column activation email with a hero image, an activate "
        "button, a fallback link and an expiry note.",
    ),
    SampleSpec(
        "banking-code",
        "Banking code",
        "A generic verification-code email with a centered code box, an "
        "expiry, a security callout and a support link.",
    ),
    SampleSpec(
        "invoice",
        "Invoice",
        "An invoice with Bill to / Payment columns, a right-aligned "
        "line-item table, a total row and a download button.",
    ),
    SampleSpec(
        "bank-statement",
        "Bank statement",
        "A statement with an opening and closing balance summary, a "
        "right-aligned transactions table and a view-statement button.",
    ),
    SampleSpec(
        "password-reset",
        "Password reset",
        "A security email with a reset button, the link expiry and a safety "
        "note for unexpected requests.",
    ),
    SampleSpec(
        "event-invite",
        "Event invite",
        "An invitation with the date, venue, a short agenda, an RSVP button "
        "and a closing note.",
    ),
    SampleSpec(
        "product-launch",
        "Product launch",
        "A launch announcement with a two-column benefit table and primary "
        "and secondary actions.",
    ),
    SampleSpec(
        "gfm-showcase",
        "GFM showcase",
        "Every supported GFM inline and block construct in a single document.",
    ),
    SampleSpec(
        "math",
        "Math",
        "Inline and display math rendered as email-safe HTML with no images, "
        "SVG or external assets.",
    ),
)


def render_sample(spec: SampleSpec, samples_dir: Path = SAMPLES_DIR) -> dict[str, Any]:
    """
    Render one curated sample through the public library.

    Args:
        spec: Metadata and id of the sample to render.
        samples_dir: Directory holding the ``<id>.md`` source files.

    Returns:
        The fixture entry with ``id``, ``label``, ``description``, the source
        ``markdown``, the rendered ``html`` and ``text``, the serialized
        ``warnings`` and the resolved ``meta`` theme.

    """
    source = (samples_dir / spec.filename).read_text(encoding="utf-8")
    result = markdown_to_email(source)
    return {
        "id": spec.id,
        "label": spec.label,
        "description": spec.description,
        "markdown": source,
        "html": result["html"],
        "text": result["text"],
        "warnings": [asdict(warning) for warning in result["warnings"]],
        "meta": result["meta"],
    }


def build_payload(samples_dir: Path = SAMPLES_DIR) -> dict[str, Any]:
    """
    Build the deterministic fixture payload.

    Args:
        samples_dir: Directory holding the ``<id>.md`` source files.

    Returns:
        A mapping with ``schemaVersion`` and the ordered ``samples`` list.

    """
    return {
        "schemaVersion": SCHEMA_VERSION,
        "samples": [render_sample(spec, samples_dir) for spec in SAMPLES],
    }


def _serialize(payload: Mapping[str, Any]) -> str:
    """Serialize a payload to stable JSON with a trailing newline."""
    return json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def write_payload(payload: Mapping[str, Any], out_path: Path = DEFAULT_OUT) -> str:
    """
    Write the fixture payload to a path.

    Args:
        payload: Mapping produced by :func:`build_payload`.
        out_path: Destination file; parent directories are created.

    Returns:
        The serialized text that was written.

    """
    text = _serialize(payload)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding="utf-8")
    return text


def main(argv: Sequence[str] | None = None) -> int:
    """
    Run the exporter command.

    Args:
        argv: Optional argument vector for tests; defaults to ``sys.argv``.

    Returns:
        ``0`` on success, or ``1`` when ``--check`` finds a stale or missing
        fixture.

    """
    parser = argparse.ArgumentParser(
        description="Export playground samples from the real amail-md library."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Fail when the target file is stale without rewriting it.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help="Destination file (default: web/src/data/samples.generated.json).",
    )
    args = parser.parse_args(argv)

    fresh = _serialize(build_payload())

    if args.check:
        try:
            existing = args.out.read_text(encoding="utf-8")
        except FileNotFoundError:
            print(
                f"{args.out} is missing; run the exporter without --check.",
                file=sys.stderr,
            )
            return 1
        if existing != fresh:
            print(
                f"{args.out} is stale; regenerate it with the exporter.",
                file=sys.stderr,
            )
            return 1
        return 0

    write_payload(build_payload(), args.out)
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
