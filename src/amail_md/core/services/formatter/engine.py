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
Formatter engine: re-emit Markdown in the house style.

Design decisions:

- **Frontmatter split/rejoin.** A leading ``---`` block is split off before any
  normalization and rejoined unchanged. The block, including both delimiters,
  is kept byte-for-byte because it is render/theme configuration and formatting
  it would change its meaning. The body is always separated from it by exactly
  one blank line.
- **Fenced code passthrough.** A fence (```` ``` ```` or ``~~~``) and everything
  up to its closing marker are copied line-for-line. Only the spacing around
  the fence block as a whole is normalized; its content never is.
- **Block-aware, not a global regex.** The body is grouped into typed blocks
  (fence, heading, table, list, paragraph). Each block is re-emitted by one
  explicit rule, which keeps blank-line handling and nesting decisions local and
  idempotent. Inline syntax is normalized only on non-code text by
  :mod:`amail_md.core.services.formatter.rules`.
- **Purity.** The function only maps a string to a string: no I/O, no state and
  no dependency on the parser selection, so the output is deterministic.

The engine is exposed through :func:`amail_md.format_markdown`; the CLI command
in :mod:`amail_md.cli` is a thin wrapper around that public function.
"""

from __future__ import annotations

import re

from amail_md.core.services.formatter.rules import (
    format_heading,
    format_inline,
    format_table,
    is_table_delimiter,
)

_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_HEADING_START_RE = re.compile(r"^ {0,3}#{1,6}(?:[ \t]|$)")
_LIST_ITEM_RE = re.compile(r"^(\s*)([-*+]|\d+[.)])[ \t]+(.*)$")


def format_markdown(source: str) -> str:
    """
    Return the canonical Markdown form of ``source``.

    Args:
        source: Markdown source that may begin with a YAML frontmatter block.

    Returns:
        The same document in the house style: one blank line between blocks,
        no leading blank lines, exactly one trailing newline, canonical
        headings/lists/tables/inline markers, and byte-preserved frontmatter
        and fenced-code content.

    """
    frontmatter, body = _split_frontmatter(source)
    formatted_body = _format_body(body)
    if not frontmatter:
        return formatted_body
    if not formatted_body:
        return f"{frontmatter}\n"
    return f"{frontmatter}\n\n{formatted_body}"


def _split_frontmatter(source: str) -> tuple[str, str]:
    """
    Split a leading YAML frontmatter block from the body.

    Args:
        source: Markdown source.

    Returns:
        ``(frontmatter, body)`` where ``frontmatter`` includes both ``---``
        lines and is empty when no complete block is present. The body keeps
        every line after the closing delimiter.

    """
    lines = source.split("\n")
    if not lines or lines[0].strip() != "---":
        return "", source
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            frontmatter = "\n".join(lines[: index + 1])
            body = "\n".join(lines[index + 1 :])
            return frontmatter, body
    return "", source


def _format_body(body: str) -> str:
    """
    Normalize the body blocks and the document framing whitespace.

    Args:
        body: Markdown after the frontmatter, if any.

    Returns:
        The formatted body ending with a single newline, or an empty string.

    """
    blocks = _collect_blocks(body.split("\n"))
    rendered = [_render_block(kind, lines) for kind, lines in blocks]
    rendered = [text for text in rendered if text]
    if not rendered:
        return ""
    return "\n\n".join(rendered) + "\n"


def _collect_blocks(lines: list[str]) -> list[tuple[str, list[str]]]:
    """
    Group source lines into typed blocks.

    Args:
        lines: Body lines without line endings.

    Returns:
        A list of ``(kind, lines)`` blocks in source order. Blank lines are
        consumed as separators and never appear in a block.

    """
    blocks: list[tuple[str, list[str]]] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
            continue
        if _FENCE_RE.match(line):
            fence, index = _collect_fence(lines, index)
            blocks.append(("fence", fence))
        elif _HEADING_START_RE.match(line):
            blocks.append(("heading", [line]))
            index += 1
        elif _is_table_start(lines, index):
            table, index = _collect_table(lines, index)
            blocks.append(("table", table))
        elif _LIST_ITEM_RE.match(line):
            items, index = _collect_list(lines, index)
            blocks.append(("list", items))
        else:
            paragraph, index = _collect_paragraph(lines, index)
            blocks.append(("paragraph", paragraph))
    return blocks


def _collect_fence(lines: list[str], index: int) -> tuple[list[str], int]:
    """
    Collect a fenced code block, delimiters included.

    Args:
        lines: Body lines.
        index: Index of the opening fence.

    Returns:
        ``(block, next_index)`` where ``block`` is copied verbatim.

    """
    opener = _FENCE_RE.match(lines[index])
    if opener is None:
        return [lines[index]], index + 1
    marker = opener.group(1)
    fence_char = marker[0]
    fence_length = len(marker)
    block = [lines[index]]
    index += 1
    while index < len(lines):
        block.append(lines[index])
        if _is_fence_close(lines[index], fence_char, fence_length):
            return block, index + 1
        index += 1
    return block, index


def _is_fence_close(line: str, fence_char: str, fence_length: int) -> bool:
    """
    Return whether a line closes a fenced code block.

    Args:
        line: Candidate line.
        fence_char: Fence character (```` ` ```` or ``~``).
        fence_length: Opening run length.

    Returns:
        ``True`` when the line is a long-enough run of ``fence_char`` followed
        only by whitespace.

    """
    stripped = line.strip()
    if not stripped or stripped[0] != fence_char:
        return False
    run_length = len(stripped) - len(stripped.lstrip(fence_char))
    return run_length >= fence_length and stripped[run_length:].strip() == ""


def _collect_table(lines: list[str], index: int) -> tuple[list[str], int]:
    """
    Collect a pipe table block.

    Args:
        lines: Body lines.
        index: Index of the header row.

    Returns:
        ``(block, next_index)`` with header, delimiter and data rows.

    """
    block = [lines[index], lines[index + 1]]
    index += 2
    while index < len(lines) and lines[index].strip() and "|" in lines[index]:
        block.append(lines[index])
        index += 1
    return block, index


def _collect_list(lines: list[str], index: int) -> tuple[list[str], int]:
    """
    Collect consecutive list item lines.

    Args:
        lines: Body lines.
        index: Index of the first item.

    Returns:
        ``(block, next_index)`` with every item line.

    """
    block: list[str] = []
    while index < len(lines) and _LIST_ITEM_RE.match(lines[index]):
        block.append(lines[index])
        index += 1
    return block, index


def _collect_paragraph(lines: list[str], index: int) -> tuple[list[str], int]:
    """
    Collect a paragraph block.

    Args:
        lines: Body lines.
        index: Index of the first paragraph line.

    Returns:
        ``(block, next_index)`` up to the next blank line or block start.

    """
    block: list[str] = []
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            break
        if block and _is_block_start(lines, index):
            break
        block.append(line)
        index += 1
    return block, index


def _is_block_start(lines: list[str], index: int) -> bool:
    """
    Return whether a line starts a non-paragraph block.

    Args:
        lines: Body lines.
        index: Line index to test.

    Returns:
        ``True`` for a fence, heading, table or list item.

    """
    line = lines[index]
    return bool(
        _FENCE_RE.match(line)
        or _HEADING_START_RE.match(line)
        or _LIST_ITEM_RE.match(line)
        or _is_table_start(lines, index)
    )


def _is_table_start(lines: list[str], index: int) -> bool:
    """
    Return whether a header line begins a pipe table.

    Args:
        lines: Body lines.
        index: Candidate header row index.

    Returns:
        ``True`` when the next line is a table delimiter row.

    """
    return (
        index + 1 < len(lines)
        and "|" in lines[index]
        and is_table_delimiter(lines[index + 1])
    )


def _render_block(kind: str, lines: list[str]) -> str:
    """
    Render one typed block to canonical Markdown.

    Args:
        kind: Block kind produced by :func:`_collect_blocks`.
        lines: Block source lines.

    Returns:
        The rendered block, without surrounding blank lines.

    """
    if kind == "fence":
        return "\n".join(lines)
    if kind == "heading":
        return format_heading(lines[0])
    if kind == "table":
        return format_table(lines)
    if kind == "list":
        return _render_list(lines)
    return "\n".join(format_inline(line) for line in lines)


def _render_list(lines: list[str]) -> str:
    """
    Render a list block with canonical markers, nesting and numbering.

    Args:
        lines: List item source lines.

    Returns:
        The rendered list block.

    """
    counters: dict[int, int] = {}
    rendered: list[str] = []
    for line in lines:
        match = _LIST_ITEM_RE.match(line)
        if match is None:
            continue
        indent = len(match.group(1).replace("\t", "    "))
        level = _indent_level(indent)
        marker = match.group(2)
        content = format_inline(match.group(3)).rstrip()
        for deeper in [key for key in counters if key > level]:
            del counters[deeper]
        if marker[0].isdigit():
            if level in counters:
                counters[level] += 1
            else:
                counters[level] = int(marker[:-1])
            bullet = f"{counters[level]}."
        else:
            counters.pop(level, None)
            bullet = "-"
        rendered.append(f"{'  ' * level}{bullet} {content}")
    return "\n".join(rendered)


def _indent_level(indent: int) -> int:
    """
    Map raw leading whitespace to a two-space nesting level.

    Args:
        indent: Number of leading whitespace characters.

    Returns:
        The nesting level, where each level is rendered with two spaces.

    """
    if indent <= 0:
        return 0
    if indent <= 2:
        return 1
    return (indent + 3) // 4
