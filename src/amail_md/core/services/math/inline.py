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

r"""
Detect inline ``$...$`` math in a text run and detect display blocks.

Delimiter rules follow ADR-017: the opening ``$`` is unescaped and followed by a
non-whitespace character other than ``$``; the closing ``$`` is unescaped,
preceded by a non-whitespace character, not followed by a digit, and on the same
line. Any other ``$`` is literal prose. ``\$`` escapes a literal dollar sign.
"""

from __future__ import annotations

from html import escape

from .render import render_math_html

# Characters that may not start a math expression after the opening dollar.
_DISPLAY_DELIMITER = "$$"


def dollar_escape_flags(raw: str) -> list[bool]:
    r"""
    Report whether each dollar sign in ``raw`` is backslash-escaped.

    The flag is true when a dollar sign is preceded by an odd number of
    consecutive backslashes. The result preserves dollar order so a later walk
    can pair it with the dollar signs of the unescaped text tokens.

    Args:
        raw: The parser's raw inline content, which keeps ``\$`` escapes.

    Returns:
        One boolean per ``$`` in ``raw``.

    """
    flags: list[bool] = []
    backslashes = 0
    for char in raw:
        if char == "\\":
            backslashes += 1
            continue
        if char == "$":
            flags.append(backslashes % 2 == 1)
        backslashes = 0
    return flags


def render_inline_text(
    text: str,
    escaped_dollars: list[bool] | None = None,
) -> str:
    """
    Render a text run to HTML, converting inline math to ``span.math``.

    Non-math text is HTML-escaped. A valid ``$...$`` pair becomes
    :func:`~.render.render_math_html`; an escaped or invalid dollar sign stays
    literal. The optional escape flags come from :func:`dollar_escape_flags` and
    are consumed in dollar order.

    Args:
        text: Unescaped text content from a parser ``text`` token.
        escaped_dollars: One flag per dollar sign in ``text``, in order.

    Returns:
        The text with inline math converted to email-safe HTML.

    """
    flags = escaped_dollars or []
    escaped_at: dict[int, bool] = {}
    flag_index = 0
    for position, char in enumerate(text):
        if char == "$":
            escaped_at[position] = (
                flags[flag_index] if flag_index < len(flags) else False
            )
            flag_index += 1
    return _scan_inline(text, escaped_at)


def extract_display_tex(raw: str) -> str | None:
    """
    Return the TeX of a paragraph that is exactly one ``$$...$$`` block.

    The whole trimmed paragraph must be a single ``$$`` sequence with a
    non-empty body. An empty block, a sequence sharing the paragraph with other
    text, or an escaped delimiter returns ``None`` so the paragraph stays
    literal prose.

    Args:
        raw: The inline token's raw content.

    Returns:
        The TeX without the delimiters and surrounding whitespace, or ``None``.

    """
    stripped = raw.strip()
    if len(stripped) < 4:
        return None
    if not (
        stripped.startswith(_DISPLAY_DELIMITER)
        and stripped.endswith(_DISPLAY_DELIMITER)
    ):
        return None
    inner = stripped[2:-2]
    if not inner.strip():
        return None
    if _DISPLAY_DELIMITER in inner:
        return None
    if _trailing_backslashes(stripped[:-2]) % 2 == 1:
        return None
    return inner.strip()


def _scan_inline(text: str, escaped_at: dict[int, bool]) -> str:
    """Scan text for valid inline math pairs and escape everything else."""
    parts: list[str] = []
    index = 0
    length = len(text)
    while index < length:
        if text[index] != "$":
            start = index
            while index < length and text[index] != "$":
                index += 1
            parts.append(escape(text[start:index], quote=False))
            continue
        if escaped_at.get(index, False):
            parts.append("$")
            index += 1
            continue
        closing = _find_closing_dollar(text, index, escaped_at)
        if closing is None:
            parts.append("$")
            index += 1
            continue
        parts.append(render_math_html(text[index + 1 : closing]))
        index = closing + 1
    return "".join(parts)


def _find_closing_dollar(
    text: str,
    opening: int,
    escaped_at: dict[int, bool],
) -> int | None:
    """Return the index of the closing dollar for ``opening``, or ``None``."""
    length = len(text)
    if opening > 0 and text[opening - 1] == "$":
        return None
    if opening + 1 >= length:
        return None
    first = text[opening + 1]
    if first.isspace() or first == "$":
        return None
    position = opening + 2
    while position < length:
        char = text[position]
        if char == "\n":
            return None
        if char != "$":
            position += 1
            continue
        if escaped_at.get(position, False):
            position += 1
            continue
        if text[position - 1].isspace():
            position += 1
            continue
        if position + 1 < length and (
            text[position + 1].isdigit() or text[position + 1] == "$"
        ):
            position += 1
            continue
        return position
    return None


def _trailing_backslashes(value: str) -> int:
    """Count the consecutive backslashes at the end of ``value``."""
    count = 0
    for char in reversed(value):
        if char != "\\":
            break
        count += 1
    return count
