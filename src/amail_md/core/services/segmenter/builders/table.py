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
Table builder: converts GenericToken to Table EmailStructure.

GFM table contract (see ``docs/planning/contracts.md`` and ADR-012):

- **Cell content is email-safe inline HTML.** Each cell is serialized from its
  ``inline`` token children with :func:`serialize_inline`, so ``**bold**``,
  ``` `code` ``` and links become ``strong``/``code``/``a`` markup while raw
  user HTML is escaped, never passed through. The MJML node emits this string
  verbatim and must not escape it a second time.
- **Alignment comes from the GFM separator row.** The parser records each
  column's alignment as a ``text-align:<value>`` style on its ``th_open`` /
  ``td_open`` tokens; this builder lifts it into ``Table.alignment`` as
  ``"left"``, ``"center"``, ``"right"`` or ``""`` for the default column.
- **Rows are normalized to the header width.** Short rows are padded with
  empty cells and extra cells are dropped, so every rendered row has exactly
  one cell per column and empty cells render empty rather than as an error.
"""

from html import escape

from amail_md.core.models.email_structure.table import Table
from amail_md.core.ports.generic_token import GenericToken

from ..inline import serialize_inline
from ..registry import register_builder

_ALIGNMENTS = ("left", "center", "right")


def _cell_html(children: list[GenericToken], index: int, cell_type: str) -> str:
    """
    Extract email-safe inline HTML for a table cell token.

    Cell opening tokens carry no content for the parsers we support; the cell
    text lives in the next ``inline`` token. Its children are serialized with
    the shared inline serializer so formatting and escaping match paragraphs
    and headings (ADR-012). Content on the cell token itself is escaped as a
    fallback.

    Args:
        children: Flat table child token list.
        index: Index of the ``th_open``/``td_open`` token.
        cell_type: Token type name (``th_open`` or ``td_open``).

    Returns:
        The cell's email-safe inline HTML (empty string for an empty cell).

    """
    token = children[index]
    close_type = cell_type.replace("_open", "_close")
    if token.content:
        return escape(token.content, quote=False)
    for j in range(index + 1, len(children)):
        nxt = children[j]
        if nxt.type == close_type:
            break
        if nxt.type == "inline":
            if nxt.children:
                return serialize_inline(nxt.children)
            if nxt.content:
                return escape(nxt.content, quote=False)
            return ""
    return ""


def _style_alignment(style: str) -> str:
    """
    Read the alignment value from a cell ``style`` attribute.

    Args:
        style: The raw ``style`` attribute from a ``th_open``/``td_open``.

    Returns:
        ``"left"``, ``"center"``, ``"right"``, or ``""`` for no alignment.

    """
    compact = style.replace(" ", "")
    for value in _ALIGNMENTS:
        if f"text-align:{value}" in compact:
            return value
    return ""


def _extract_headers(token: GenericToken) -> list[str]:
    """
    Extract header cells from table token children.

    Walks flat children between ``thead_open`` and ``thead_close`` and reads
    each ``th_open`` cell's text.

    Args:
        token: A GenericToken of type table_open.

    Returns:
        List of header strings.

    """
    headers: list[str] = []
    in_thead = False
    in_row = False
    children = token.children
    for i, child in enumerate(children):
        if child.type == "thead_open":
            in_thead = True
        elif child.type == "thead_close":
            in_thead = False
        elif in_thead:
            if child.type == "tr_open":
                in_row = True
            elif child.type == "tr_close":
                in_row = False
            elif in_row and child.type == "th_open":
                headers.append(_cell_html(children, i, "th_open"))
    return headers


def _extract_rows(token: GenericToken) -> list[list[str]]:
    """
    Extract data rows from table token children.

    Walks flat children between ``tbody_open`` and ``tbody_close`` and reads
    each ``td_open`` cell's text.

    Args:
        token: A GenericToken of type table_open.

    Returns:
        List of rows, each row being a list of cell strings.

    """
    rows: list[list[str]] = []
    in_tbody = False
    in_row = False
    current_row: list[str] = []
    children = token.children
    for i, child in enumerate(children):
        if child.type == "tbody_open":
            in_tbody = True
        elif child.type == "tbody_close":
            in_tbody = False
        elif in_tbody:
            if child.type == "tr_open":
                in_row = True
                current_row = []
            elif child.type == "tr_close":
                in_row = False
                rows.append(current_row)
            elif in_row and child.type == "td_open":
                current_row.append(_cell_html(children, i, "td_open"))
    return rows


def _extract_alignment(token: GenericToken) -> list[str] | None:
    """
    Read per-column alignment from the header row cells.

    Both parser adapters record the GFM separator alignment as a
    ``text-align:<value>`` style on each header ``th_open`` token. A column
    without a delimiter marker yields ``""`` (default alignment).

    Args:
        token: A GenericToken of type table_open.

    Returns:
        One alignment string per column, or ``None`` when no column declares
        an alignment.

    """
    values: list[str] = []
    in_row = False
    for child in token.children:
        if child.type == "tr_open":
            in_row = True
        elif child.type == "tr_close":
            break
        elif in_row and child.type in {"th_open", "td_open"}:
            values.append(_style_alignment(child.attrs.get("style", "")))
    if not values or all(value == "" for value in values):
        return None
    return values


def _normalize_rows(rows: list[list[str]], columns: int) -> list[list[str]]:
    """
    Pad or trim every row to exactly ``columns`` cells.

    Args:
        rows: Extracted data rows.
        columns: Column count taken from the header row.

    Returns:
        Rows with a fixed cell count; short rows are padded with empty cells.

    """
    if columns <= 0:
        return rows
    return [(row + [""] * columns)[:columns] for row in rows]


@register_builder("table_open")
def build_table(token: GenericToken) -> Table:
    """
    Build a Table from a table_open token.

    Cell text is taken from the inline tokens inside each ``th``/``td`` and
    serialized to email-safe inline HTML. Column alignment is lifted from the
    header cells' separator-derived styles, and data rows are normalized to the
    header column count so ragged input still renders a rectangular table.

    Args:
        token: A GenericToken of type ``table_open``.

    Returns:
        A Table EmailStructure instance.

    """
    headers = _extract_headers(token)
    rows = _extract_rows(token)
    columns = len(headers)
    if columns == 0 and rows:
        columns = max(len(row) for row in rows)
    return Table(
        headers=headers,
        rows=_normalize_rows(rows, columns),
        alignment=_extract_alignment(token),
    )
