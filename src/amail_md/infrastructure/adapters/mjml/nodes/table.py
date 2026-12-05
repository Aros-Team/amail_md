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
Table MJML node: renders Table EmailStructure to ``<mj-table>``.

Email-safe table contract:

- The output is a real HTML ``<table>`` (via ``<mj-table>``), not a
  CSS-grid/flex layout. MJML's global reset applies ``border-collapse:
  collapse`` and the ``mso-table-lspace``/``mso-table-rspace`` resets to
  ``table, td``, so borders collapse consistently and Outlook spacing is
  neutralized without per-cell hacks.
- Every ``th``/``td`` receives explicit cell padding so cells keep breathing
  room when borders or backgrounds are styled later.
- Per-column alignment from the GFM separator row is emitted as an inline
  ``text-align`` on each header and data cell; a default (unset) column gets
  no ``text-align`` declaration.
- Cell text is already email-safe inline HTML produced by the segmenter
  (ADR-012): ``strong``/``em``/``del``/``code``/``a`` are emitted as markup and
  raw user HTML is already escaped. This node inserts the string verbatim and
  must **not** escape it again.
- Row cells are normalized to the header column count by the builder, so the
  node can render every row uniformly; empty cells render as empty ``td``.
"""

from amail_md.core.models.email_structure.table import Table

from ..registry import register_node

_ALIGNMENTS = {"left", "center", "right"}
_CELL_PADDING = "8px 12px"


def _cell_style(alignment: str | None) -> str:
    """
    Build the inline style for one table cell.

    Args:
        alignment: Per-column alignment (``left``, ``center``, ``right``) or
            ``None``/empty for the default column alignment.

    Returns:
        A ``style`` attribute string (including the leading space), or an
        empty string when no style is needed.

    """
    declarations = [f"padding:{_CELL_PADDING}"]
    if alignment in _ALIGNMENTS:
        declarations.append(f"text-align:{alignment}")
    return f' style="{";".join(declarations)}"'


def _alignment_at(element: Table, index: int) -> str | None:
    """
    Return the alignment for a column, tolerating a missing/short list.

    Args:
        element: The Table being rendered.
        index: Zero-based column index.

    Returns:
        The alignment string or ``None`` when unset.

    """
    if element.alignment and index < len(element.alignment):
        return element.alignment[index] or None
    return None


@register_node(Table)
def render_table(element: Table) -> str:
    """
    Render a Table to an MJML ``<mj-table>`` element.

    Emits a header row (when present) and one row per data row. Each cell
    carries its padded, per-column-aligned style and the cell's email-safe
    inline HTML verbatim.

    Args:
        element: The Table EmailStructure to render.

    Returns:
        An MJML string ``<mj-table>...</mj-table>``.

    """
    lines = ["<mj-table>"]

    # Header row
    if element.headers:
        lines.append("  <tr>")
        for i, header in enumerate(element.headers):
            style = _cell_style(_alignment_at(element, i))
            lines.append(f"    <th{style}>{header}</th>")
        lines.append("  </tr>")

    # Data rows
    for row in element.rows:
        lines.append("  <tr>")
        for i, cell in enumerate(row):
            style = _cell_style(_alignment_at(element, i))
            lines.append(f"    <td{style}>{cell}</td>")
        lines.append("  </tr>")

    lines.append("</mj-table>")
    return "\n".join(lines)
