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
Canonical Markdown rules used by the formatter engine.

The formatter is block-aware: the engine splits the body into typed blocks
(raw fences, headings, lists, tables and paragraphs) and each block delegates
the per-line syntax work to the rules in this module.

The rules are line-oriented rather than a full AST round-trip. The shared
parser token stream exposes block structure but not the original inline
emphasis spelling, so canonicalizing ``__bold__``/``*italic*`` from tokens
would require guessing at the parser's rendering. A small explicit inline
normalizer over non-code text is deterministic and keeps the formatter a pure
function. Inline code spans are protected before any rewrite and fenced code
is copied byte-for-byte by the engine, so neither ever passes through these
rules.
"""

from __future__ import annotations

import re

_HEADING_RE = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*$")
_CODE_SPAN_RE = re.compile(r"(`+)(.+?)\1")
_LINK_RE = re.compile(r"\[([^\]]*)\]\(\s*([^)]*?)\s*\)")
_BOLD_RE = re.compile(r"__(.+?)__")
_ITALIC_RE = re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)")
_ATTRIBUTE_RE = re.compile(r"\{([^{}]*)\}")
_PLACEHOLDER_RE = re.compile(r"\x00(\d+)\x00")
_DELIMITER_CELL_RE = re.compile(r"^:?-{3,}:?$")


def is_table_delimiter(line: str) -> bool:
    """
    Return whether a line is a Markdown table delimiter row.

    Args:
        line: Candidate source line.

    Returns:
        ``True`` when every pipe-separated cell is a valid delimiter cell.

    """
    cells = _split_row(line)
    return bool(cells) and all(_DELIMITER_CELL_RE.match(cell) for cell in cells)


def format_heading(line: str) -> str:
    """
    Return a heading line in canonical ATX form.

    Args:
        line: A heading source line.

    Returns:
        The ``#`` markers followed by one space and the text, with closing
        hashes and surrounding whitespace removed.

    """
    match = _HEADING_RE.match(line)
    if match is None:
        return line.strip()
    hashes = match.group(1)
    text = (match.group(2) or "").rstrip()
    text = re.sub(r"[ \t]+#+$", "", text).strip()
    return f"{hashes} {text}".rstrip()


def format_inline(text: str) -> str:
    """
    Normalize inline Markdown markers on a single line.

    Inline code spans are protected first so their content is never rewritten.
    Links lose internal padding, strong emphasis becomes ``**...**``, emphasis
    becomes ``_..._``, and attribute lists are space-separated.

    Args:
        text: A single Markdown line that is not fenced-code content.

    Returns:
        The line with canonical inline markers.

    """
    protected: list[str] = []

    def _protect(match: re.Match[str]) -> str:
        """Replace one inline code span with a stable placeholder."""
        content = match.group(2)
        longest = max((len(chunk) for chunk in re.findall(r"`+", content)), default=0)
        ticks = "`" * (longest + 1)
        protected.append(f"{ticks}{content}{ticks}")
        return f"\x00{len(protected) - 1}\x00"

    def _restore(match: re.Match[str]) -> str:
        """Replace one placeholder with its normalized code span."""
        return protected[int(match.group(1))]

    text = _CODE_SPAN_RE.sub(_protect, text)
    text = _LINK_RE.sub(
        lambda match: f"[{match.group(1).strip()}]({match.group(2).strip()})", text
    )
    text = _BOLD_RE.sub(lambda match: f"**{match.group(1)}**", text)
    text = _ITALIC_RE.sub(lambda match: f"_{match.group(1)}_", text)
    text = _ATTRIBUTE_RE.sub(
        lambda match: "{" + " ".join(match.group(1).split()) + "}", text
    )
    return _PLACEHOLDER_RE.sub(_restore, text)


def format_table(lines: list[str]) -> str:
    """
    Return a table block with padded columns and preserved alignment.

    Args:
        lines: Table source lines: header, delimiter row and optional data rows.

    Returns:
        The canonical, pipe-delimited table block.

    """
    rows = [_split_row(line) for line in lines]
    header = rows[0]
    delimiters = rows[1]
    data = rows[2:]

    column_count = len(header)
    alignments = [
        _alignment(delimiters[index] if index < len(delimiters) else "")
        for index in range(column_count)
    ]
    normalized_header = _normalize_row(header, column_count)
    normalized_data = [_normalize_row(row, column_count) for row in data]

    widths: list[int] = []
    for index in range(column_count):
        candidates = [len(normalized_header[index])]
        candidates.extend(len(row[index]) for row in normalized_data)
        widths.append(max(max(candidates), _minimum_width(alignments[index])))

    rendered = [_render_row(normalized_header, widths)]
    separators = [
        _separator(width, alignment)
        for width, alignment in zip(widths, alignments, strict=True)
    ]
    rendered.append(f"| {' | '.join(separators)} |")
    rendered.extend(_render_row(row, widths) for row in normalized_data)
    return "\n".join(rendered)


def _split_row(line: str) -> list[str]:
    """
    Split a pipe table row into stripped cells.

    Args:
        line: A table row, with or without leading/trailing pipes.

    Returns:
        The stripped cell values.

    """
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _normalize_row(row: list[str], column_count: int) -> list[str]:
    """
    Normalize a row to the table width.

    Args:
        row: Raw cell values.
        column_count: Number of columns in the table.

    Returns:
        Cells with inline markers normalized, truncated or padded to width.

    """
    cells = [format_inline(cell) for cell in row[:column_count]]
    return cells + [""] * (column_count - len(cells))


def _alignment(cell: str) -> str:
    """
    Return the alignment encoded by a delimiter cell.

    Args:
        cell: A delimiter row cell.

    Returns:
        One of ``none``, ``left``, ``center`` or ``right``.

    """
    marker = cell.strip()
    starts = marker.startswith(":")
    ends = marker.endswith(":")
    if starts and ends:
        return "center"
    if starts:
        return "left"
    if ends:
        return "right"
    return "none"


def _minimum_width(alignment: str) -> int:
    """
    Return the minimum column width for an alignment.

    Args:
        alignment: Alignment keyword produced by :func:`_alignment`.

    Returns:
        A width that leaves at least three dashes in the delimiter cell.

    """
    if alignment == "center":
        return 5
    if alignment in {"left", "right"}:
        return 4
    return 3


def _separator(width: int, alignment: str) -> str:
    """
    Return a delimiter cell of the requested width and alignment.

    Args:
        width: Column width in characters.
        alignment: Alignment keyword produced by :func:`_alignment`.

    Returns:
        The delimiter cell text.

    """
    if alignment == "left":
        return ":" + "-" * (width - 1)
    if alignment == "right":
        return "-" * (width - 1) + ":"
    if alignment == "center":
        return ":" + "-" * (width - 2) + ":"
    return "-" * width


def _render_row(cells: list[str], widths: list[int]) -> str:
    """
    Render one padded, pipe-delimited table row.

    Args:
        cells: Normalized cells for the row.
        widths: Column widths.

    Returns:
        The rendered row.

    """
    padded = [cell.ljust(width) for cell, width in zip(cells, widths, strict=True)]
    return f"| {' | '.join(padded)} |"
