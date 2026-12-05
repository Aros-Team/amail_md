# Copyright 2026 Aros Team
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
amail-md: Markdown to email HTML converter.

Public API:
    - ``verify_markdown(source)`` — validate markdown through the
      segmenter and linter pipeline.
    - ``markdown_to_email(source)`` — convert markdown to email-safe HTML.
"""

from __future__ import annotations

import re
from typing import Any

from amail_md.core.models.lint.errors import ValidationError
from amail_md.core.services.linter.engine import Linter
from amail_md.core.services.segmenter.engine import segment
from amail_md.infrastructure.adapters.markdown_parser import MarkdownItParser


def _strip_frontmatter(source: str) -> tuple[str, int]:
    """
    Strip a leading YAML frontmatter block from markdown source.

    Args:
        source: Markdown source that may begin with a ``---`` line.

    Returns:
        A tuple of ``(body, line_offset)``. ``line_offset`` is the number of
        source lines occupied by the frontmatter, so body line 1 maps to
        source line ``line_offset + 1``. When no complete frontmatter block is
        present, returns ``(source, 0)``.

    """
    lines = source.splitlines()
    if not lines or lines[0].strip() != "---":
        return source, 0

    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            body = "\n".join(lines[index + 1 :])
            return body, index + 1

    return source, 0


def _error_needle(error: ValidationError) -> str:
    """
    Extract the source value that identifies an error's location.

    Relative-URL and missing-alt messages end with the offending URL or src.
    The missing-href rule identifies the button by its text.

    Args:
        error: A ValidationError produced by the linter rules.

    Returns:
        The ``href``, ``src``, or text to search for in the source, or an empty
        string when the message exposes no locatable value.

    """
    if error.code == "BUTTON_MISSING_HREF":
        match = re.search(r"'([^']*)'", error.message)
        return match.group(1) if match else ""

    match = re.search(r": (\S+)$", error.message)
    return match.group(1) if match else ""


def _map_line(body: str, offset: int, needle: str) -> int:
    """
    Map a finding back to its one-based source line.

    Args:
        body: Markdown body after frontmatter was removed.
        offset: Number of source lines occupied by the frontmatter.
        needle: ``href``, ``src``, or text to locate in the body.

    Returns:
        The one-based source line containing the needle, or ``1`` when the
        needle is empty or cannot be found.

    """
    if not needle:
        return 1

    for index, line in enumerate(body.splitlines(), start=1):
        if needle in line:
            return index + offset

    return 1


def verify_markdown(source: str) -> list[ValidationError]:
    """
    Validate markdown through the segmenter and linter pipeline.

    Strips leading YAML frontmatter, parses the remaining document with
    :class:`~amail_md.infrastructure.adapters.markdown_parser.MarkdownItParser`,
    segments the tokens into ``EmailStructure`` elements, and runs the
    :class:`~amail_md.core.services.linter.engine.Linter` rules over them.

    Rules report line ``0`` because ``EmailStructure`` elements carry no
    source position. This function maps each finding back to the original
    source by searching for the offending ``href``/``src``/text and adding the
    frontmatter line offset. When the value cannot be found, the error falls
    back to line ``1`` so the contract always reports a positive line number.

    Args:
        source: Markdown source with optional YAML frontmatter.

    Returns:
        List of ValidationError (empty if valid).

    """
    body, offset = _strip_frontmatter(source)
    parser = MarkdownItParser()
    elements = segment(parser.parse(body))
    findings = Linter().run(elements)

    errors: list[ValidationError] = []
    for finding in findings:
        errors.append(
            ValidationError(
                line=_map_line(body, offset, _error_needle(finding)),
                column=finding.column,
                code=finding.code,
                message=finding.message,
                suggestion=finding.suggestion,
                severity=finding.severity,
            )
        )

    return errors


def markdown_to_email(source: str) -> dict[str, Any]:
    """
    Convert markdown to email-safe HTML.

    Takes a markdown document and returns a dict with html, text, meta,
    and optional warnings.

    Args:
        source: Markdown source with optional YAML frontmatter.

    Returns:
        Dict with 'html', 'text', 'meta', and optional 'warnings' keys.

    """
    from amail_md.core.orchestrator import markdown_to_email_parts

    result = markdown_to_email_parts(source)
    return {
        "html": result["html"],
        "text": source,
        "meta": {},
        "warnings": [],
    }


def main() -> None:
    """Run the amail-md command-line tool."""
    from amail_md.cli import main as cli_main

    cli_main()
