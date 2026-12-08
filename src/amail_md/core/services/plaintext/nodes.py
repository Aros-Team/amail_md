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
Per-element plaintext renderers and deterministic block joining.

Every :class:`~amail_md.core.models.email_structure.base.EmailStructure`
subclass has exactly one renderer registered here. A renderer returns the
element as plain text, ``""`` for an element with no visible content, or
``None`` for a spacer (which contributes only an extra blank line). A missing
renderer is a contract gap and raises ``NotImplementedError``.

Blocks are joined by exactly one blank line. A spacer adds one further blank
line between its neighbours, and spacers at the start or end of the document
never produce leading or trailing blank lines. The result contains no trailing
spaces and no trailing newline; :func:`~.engine.render_plaintext` adds the
single final newline.
"""

from __future__ import annotations

from functools import singledispatch

from amail_md.core.models.email_structure import (
    Button,
    Callout,
    Card,
    Chart,
    Code,
    Columns,
    Divider,
    EmailStructure,
    Footnotes,
    Heading,
    Image,
    Kpis,
    Link,
    List,
    MathBlock,
    Paragraph,
    Quote,
    Rating,
    Spacer,
    Sparkline,
    Steps,
    Table,
)
from amail_md.core.models.email_structure.sparkline import sparkline_glyphs
from amail_md.core.services.math import math_to_text

from .inline import (
    html_to_text,
    image_to_text,
    link_to_text,
    quote_text_to_plain,
)
from .wrap import collapse_whitespace, wrap_prose


@singledispatch
def render_element(element: EmailStructure) -> str | None:
    """
    Render one element through its registered plaintext renderer.

    Args:
        element: Typed email structure element.

    Returns:
        The element as plain text, ``""`` when it has no visible content, or
        ``None`` when the element is a spacer.

    Raises:
        NotImplementedError: When no renderer is registered for the element
            type. A new element without a plaintext rule is a contract gap.

    """
    raise NotImplementedError(
        f"No plaintext renderer registered for {type(element).__name__}"
    )


@render_element.register
def _render_heading(element: Heading) -> str:
    """Render a heading as its flattened visible text."""
    return wrap_prose(html_to_text(element.text))


@render_element.register
def _render_paragraph(element: Paragraph) -> str:
    """Render a paragraph as wrapped flattened prose."""
    return wrap_prose(html_to_text(element.text))


@render_element.register
def _render_button(element: Button) -> str:
    """Render a button as ``text (href)``."""
    return wrap_prose(link_to_text(element.text, element.href))


@render_element.register
def _render_link(element: Link) -> str:
    """Render a standalone link as ``text (href)``."""
    return wrap_prose(link_to_text(element.text, element.href))


@render_element.register
def _render_image(element: Image) -> str:
    """Render an image as ``alt (src)`` or just ``src``."""
    return wrap_prose(image_to_text(element.alt, element.src))


@render_element.register
def _render_list(element: List) -> str:
    """Render list items with dash, number or task-glyph prefixes."""
    lines: list[str] = []
    for index, item in enumerate(element.items):
        state = element.task_states[index] if index < len(element.task_states) else None
        if state is not None:
            prefix = "- ☑ " if state else "- ☐ "
        elif element.ordered:
            prefix = f"{index + 1}. "
        else:
            prefix = "- "
        wrapped = wrap_prose(
            html_to_text(item),
            initial_indent=prefix,
            subsequent_indent=" " * len(prefix),
        )
        lines.append(wrapped or prefix.rstrip())
    return "\n".join(lines)


@render_element.register
def _render_quote(element: Quote) -> str:
    """Render a quote with every line prefixed by ``> ``."""
    return wrap_prose(
        quote_text_to_plain(element.text),
        initial_indent="> ",
        subsequent_indent="> ",
    )


@render_element.register
def _render_code(element: Code) -> str:
    """Render a code block indented four spaces, without wrapping."""
    lines = element.code.splitlines()
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        return ""
    return "\n".join(("    " + line.rstrip()) if line.strip() else "" for line in lines)


@render_element.register
def _render_math_block(element: MathBlock) -> str:
    """Render a display math block as readable linear math."""
    return wrap_prose(math_to_text(element.tex))


@render_element.register
def _render_table(element: Table) -> str:
    """Render a table as tab-separated header and data rows."""
    rows: list[list[str]] = []
    if element.headers:
        rows.append(element.headers)
    rows.extend(element.rows)
    lines: list[str] = []
    for row in rows:
        cells = [collapse_whitespace(html_to_text(cell)) for cell in row]
        lines.append("\t".join(cells))
    return "\n".join(lines)


@render_element.register
def _render_divider(_element: Divider) -> str:
    """Render a divider as a ``---`` content line."""
    return "---"


@render_element.register
def _render_spacer(_element: Spacer) -> None:
    """Render a spacer as a blank-line contribution only."""


@render_element.register
def _render_columns(element: Columns) -> str:
    """Flatten column cells in reading order with one blank line between."""
    cells = [render_blocks(column.children) for column in element.columns]
    return "\n\n".join(cell for cell in cells if cell)


@render_element.register
def _render_card(element: Card) -> str:
    """Render a card as its children joined as ordinary blocks."""
    return render_blocks(element.children)


@render_element.register
def _render_callout(element: Callout) -> str:
    """Render a callout with an uppercase variant label and one blank line."""
    label = f"[{element.variant.upper()}]"
    body = render_blocks(element.children)
    return f"{label}\n\n{body}" if body else label


#: Bracketed plaintext marker for each tracker state.
_STEP_PREFIXES: dict[str, str] = {
    "done": "[x] ",
    "current": "[→] ",
    "pending": "[ ] ",
}


@render_element.register
def _render_kpis(element: Kpis) -> str:
    """Render one ``Label: Value`` line per KPI."""
    return "\n".join(f"{item.label}: {item.value}" for item in element.items)


@render_element.register
def _render_steps(element: Steps) -> str:
    """Render one bracketed marker line per step."""
    return "\n".join(
        f"{_STEP_PREFIXES[item.state]}{item.text}" for item in element.items
    )


@render_element.register
def _render_rating(element: Rating) -> str:
    """Render five glyphs, filled then empty, plus the numeric score."""
    filled = "★" * element.value
    empty = "☆" * (5 - element.value)
    return f"{filled}{empty} ({element.value}/5)"


#: Block drawn for each plaintext chart unit and the maximum bar length.
_CHART_BLOCK = "█"
_CHART_UNITS = 10

#: En dash (U+2013) separating the sparkline range endpoints.
_EN_DASH = "\u2013"


def _format_number(value: float) -> str:
    """
    Format a numeric value without a trailing ``.0`` for integral numbers.

    Args:
        value: Finite numeric value.

    Returns:
        ``420`` for ``420.0`` and ``2.1`` for ``2.1``.

    """
    return str(int(value)) if value.is_integer() else f"{value:g}"


def _chart_bar(value: float, maximum: float) -> str:
    """
    Return the proportional plaintext bar for one chart value.

    The bar has ``round(value / maximum * 10)`` blocks, with at least one block
    for a positive value. A zero value, an all-zero series or a non-positive
    maximum draws no blocks, so no division by zero occurs.

    Args:
        value: Bar value.
        maximum: Largest value in the series.

    Returns:
        A run of ``█`` blocks, possibly empty.

    """
    if value <= 0 or maximum <= 0:
        return ""
    return _CHART_BLOCK * max(1, round(value / maximum * _CHART_UNITS))


@render_element.register
def _render_chart(element: Chart) -> str:
    """Render one ``Label: █████ Value`` line per chart item."""
    maximum = max((item.value for item in element.items), default=0.0)
    lines: list[str] = []
    for item in element.items:
        value = _format_number(item.value)
        bar = _chart_bar(item.value, maximum)
        line = f"{item.label}: {bar} {value}" if bar else f"{item.label}: {value}"
        lines.append(line)
    return "\n".join(lines)


@render_element.register
def _render_sparkline(element: Sparkline) -> str:
    """Render the glyph run followed by the ``min-max`` range."""
    if not element.values:
        return ""
    lowest = min(element.values)
    highest = max(element.values)
    glyphs = sparkline_glyphs(element.values)
    return f"{glyphs} {_format_number(lowest)}{_EN_DASH}{_format_number(highest)}"


@render_element.register
def _render_footnotes(element: Footnotes) -> str:
    """Render notes in number order, one line per note."""
    lines: list[str] = []
    for note in sorted(element.notes, key=lambda item: item.number):
        paragraphs = [
            collapse_whitespace(html_to_text(paragraph))
            for paragraph in note.paragraphs
        ]
        text = " ".join(part for part in paragraphs if part)
        lines.append(f"[{note.number}] {text}" if text else f"[{note.number}]")
    return "\n".join(lines)


def render_blocks(elements: list[EmailStructure]) -> str:
    """
    Render and join a sequence of elements into one plaintext block string.

    Elements are rendered in document order. Empty blocks are skipped, spacers
    add one extra blank line between neighbours, and no leading or trailing
    blank line is emitted.

    Args:
        elements: Elements to render, such as a document body or a column cell.

    Returns:
        The joined blocks without a trailing newline, or ``""`` when nothing
        renders.

    """
    parts: list[str] = []
    gaps: list[int] = []
    pending_spacers = 0
    for element in elements:
        rendered = render_element(element)
        if rendered is None:
            pending_spacers += 1
            continue
        block = rendered.rstrip("\n")
        if not block.strip():
            continue
        if parts:
            gaps.append(pending_spacers)
        parts.append(block)
        pending_spacers = 0
    if not parts:
        return ""
    output = [parts[0]]
    for index in range(1, len(parts)):
        output.append("\n" * (2 + gaps[index - 1]))
        output.append(parts[index])
    return "".join(output)
