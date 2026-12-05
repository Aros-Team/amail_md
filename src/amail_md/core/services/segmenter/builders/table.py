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

"""Table builder: converts GenericToken to Table EmailStructure."""

from amail_md.core.models.email_structure.table import Table
from amail_md.core.ports.generic_token import GenericToken

from ..registry import register_builder


def _cell_text(children: list[GenericToken], index: int, cell_type: str) -> str:
    """
    Extract text for a table cell token.

    Prefers content carried by the cell token itself; falls back to the next
    inline token's content (markdown-it puts cell text in an inline sibling).

    Args:
        children: Flat table child token list.
        index: Index of the th_open/td_open token.
        cell_type: Token type name (``th_open`` or ``td_open``).

    Returns:
        The cell text content.

    """
    token = children[index]
    if token.content:
        return token.content
    for j in range(index + 1, len(children)):
        nxt = children[j]
        if nxt.type == cell_type.replace("_open", "_close"):
            break
        if nxt.type == "inline" and nxt.content:
            return nxt.content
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
                headers.append(_cell_text(children, i, "th_open"))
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
                current_row.append(_cell_text(children, i, "td_open"))
    return rows


@register_builder("table_open")
def build_table(token: GenericToken) -> Table:
    """
    Build a Table from a table_open token.

    Reads header/row cell text from inline tokens inside th/td cells when the
    cell tokens themselves carry no content (markdown-it table shape).

    Args:
        token: A GenericToken of type ``table_open``.

    Returns:
        A Table EmailStructure instance.

    """
    return Table(
        headers=_extract_headers(token),
        rows=_extract_rows(token),
    )
