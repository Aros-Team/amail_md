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
    - ``markdown_to_email(source, config=None, config_override=False)`` —
      convert markdown to email-safe HTML plus rendered plaintext, with a
      resolved theme and warnings.
    - ``format_markdown(source)`` — normalize Markdown to the house style
      without changing its meaning.
"""

from __future__ import annotations

from dataclasses import asdict, replace
from typing import Any

from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.lint.errors import ValidationError
from amail_md.core.services.configurer.engine import parse_frontmatter, resolve_theme
from amail_md.core.services.linter.engine import Linter
from amail_md.core.services.plaintext import render_plaintext
from amail_md.core.services.segmenter.engine import segment
from amail_md.infrastructure.adapters.highlight import highlight_warnings
from amail_md.infrastructure.adapters.parser import get_parser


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


def _offset_findings(
    findings: list[ValidationError], line_offset: int
) -> list[ValidationError]:
    """
    Shift body-relative finding lines by the frontmatter line offset.

    Args:
        findings: Linter findings with body-relative one-based lines.
        line_offset: Number of source lines occupied by the frontmatter.

    Returns:
        The same findings with source-relative lines when an offset applies.

    """
    if not line_offset:
        return findings
    return [
        replace(finding, line=finding.line + line_offset) if finding.line else finding
        for finding in findings
    ]


def verify_markdown(source: str) -> list[ValidationError]:
    """
    Validate markdown through the segmenter and linter pipeline.

    Strips leading YAML frontmatter, parses the remaining document with the
    comrak parser returned by
    :func:`~amail_md.infrastructure.adapters.parser.get_parser`, segments the
    tokens into ``EmailStructure`` elements, and runs the
    :class:`~amail_md.core.services.linter.engine.Linter` rules over them.
    comrak is the only parser (ADR-015).

    Findings carry the one-based ``line``/``column`` propagated from the
    markdown token that produced each element. When frontmatter was removed,
    its line offset is added so reported positions refer to the original
    source.

    Args:
        source: Markdown source with optional YAML frontmatter.

    Returns:
        List of ValidationError (empty if valid).

    """
    body, offset = _strip_frontmatter(source)
    parser = get_parser()
    elements = segment(parser.parse(body))
    return _offset_findings(Linter().run(elements), offset)


def markdown_to_email(
    source: str,
    config: dict[str, Any] | None = None,
    config_override: bool = False,
) -> dict[str, Any]:
    """
    Convert markdown to email-safe HTML with a resolved theme.

    Leading YAML frontmatter is render/theme configuration only. It never
    carries send metadata such as ``subject``, ``preheader``, recipients, or
    headers; unknown keys are ignored. The rendered document is produced from
    the body with the frontmatter block removed.

    Configuration precedence:

    - No frontmatter: ``config`` feeds the theme.
    - Frontmatter present and ``config_override=False``: ``config`` is ignored.
    - Frontmatter present and ``config_override=True``: ``config`` replaces the
      frontmatter theme.

    The resolved theme is applied to the generated HTML: body background and
    content width, body text color and font family, boxed border radius, accent
    color, per-heading font families, and bold headings. Relative image ``src``
    values are resolved against ``resources-origin`` when configured; absolute
    URLs are preserved.

    Args:
        source: Markdown source with optional YAML frontmatter.
        config: Theme configuration with the same keys as frontmatter.
        config_override: Whether ``config`` replaces an existing frontmatter
            theme.

    Returns:
        Dict with ``html`` (email-safe HTML), ``text`` (rendered plaintext
        derived from the ``EmailStructure``, see ADR-016), ``meta`` (the
        resolved theme as a mapping), and ``warnings`` (linter findings mapped
        to source lines).

        ``text`` is not the Markdown source and not the HTML with tags
        stripped. Frontmatter is excluded; only the body is rendered. Prose
        wraps at 72 columns, links render as ``text (URL)``, tables use tabs,
        code is indented four spaces, quotes use ``> `` and footnotes use
        ``[n]``. Output is deterministic and ends with exactly one newline.

        When the resolved theme sets ``resources-origin``, relative image
        ``src`` values are resolved during rendering, so ``warnings`` omits the
        ``IMAGE_RELATIVE_URL`` finding for them. Relative link and button
        warnings are still reported because only images are resolved.

    """
    from amail_md.core.orchestrator import markdown_to_email_parts

    frontmatter = parse_frontmatter(source)
    has_frontmatter = frontmatter.line_offset > 0
    effective_config = _effective_config(
        frontmatter.config, has_frontmatter, config, config_override
    )
    theme = resolve_theme(effective_config)
    result = markdown_to_email_parts(frontmatter.body, theme)

    warnings = _lint_warnings(result["elements"], frontmatter.line_offset)
    # A relative image src is intentional when ``resources-origin`` is set: the
    # renderer resolves it before output, so the raw-element relative-URL finding
    # is a false positive. Links and buttons are not resolved, so their warnings
    # stay.
    if theme.resources_origin:
        warnings = [
            warning for warning in warnings if warning.code != "IMAGE_RELATIVE_URL"
        ]

    return {
        "html": result["html"],
        "text": render_plaintext(result["elements"]),
        "meta": asdict(theme),
        "warnings": warnings,
    }


def _effective_config(
    frontmatter_config: dict[str, Any] | None,
    has_frontmatter: bool,
    config: dict[str, Any] | None,
    config_override: bool,
) -> dict[str, Any] | None:
    """
    Select the raw configuration that feeds the theme.

    Args:
        frontmatter_config: Mapping parsed from the frontmatter block, if any.
        has_frontmatter: Whether a closed frontmatter block was present.
        config: Configuration passed to the public API.
        config_override: Whether ``config`` replaces an existing frontmatter.

    Returns:
        The mapping to resolve into a theme.

    """
    if not has_frontmatter:
        return config
    if config_override:
        return config
    return frontmatter_config


def _lint_warnings(
    elements: list[EmailStructure], line_offset: int
) -> list[ValidationError]:
    """
    Run the linter and shift findings to source-relative lines.

    Args:
        elements: Typed EmailStructure objects produced by the segmenter.
        line_offset: Number of source lines occupied by the frontmatter.

    Returns:
        Linter findings with one-based source line numbers, plus highlighting
        fallback warnings for code blocks that could not be highlighted.

    """
    findings = Linter().run(elements)
    findings.extend(highlight_warnings(elements))
    return _offset_findings(findings, line_offset)


def format_markdown(source: str) -> str:
    """
    Normalize Markdown to the canonical house style.

    This is a pure function: it maps a Markdown string to another Markdown
    string with no I/O or hidden state. It normalizes block spacing, headings,
    lists, tables, inline emphasis and attribute lists, while leaving the
    meaning of the document unchanged. Leading YAML frontmatter and the content
    of fenced code blocks are preserved byte-for-byte.

    The formatter is token/block aware and reuses the same canonical rules as
    the render pipeline, but it does not require ``typer`` or any optional CLI
    dependency and never calls the parser.

    Args:
        source: Markdown source with optional YAML frontmatter.

    Returns:
        The same document in canonical Markdown form.

    """
    from amail_md.core.services.formatter.engine import (
        format_markdown as _format_markdown,
    )

    return _format_markdown(source)


def main() -> None:
    """Run the amail-md command-line tool."""
    from amail_md.cli import main as cli_main

    cli_main()
