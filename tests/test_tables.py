"""
End-to-end tests for GFM tables through ``markdown_to_email``.

Covers the table contract from ``docs/planning/contracts.md``:

- header row plus multiple data rows with several columns;
- per-column alignment inferred from the GFM separator row
  (``:---`` left, ``:---:`` center, ``---:`` right, ``---`` default);
- cell content rendered as email-safe inline HTML (strong, code, links), never
  literal Markdown markers;
- raw HTML in a cell escaped as text, never passed through;
- empty and ragged rows normalized to the header column count.

The comrak parser is used: it is the only parser (ADR-015).

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

import re

from amail_md import markdown_to_email


def _render(source: str) -> str:
    """Render ``source`` to email HTML with the comrak parser."""
    return markdown_to_email(source)["html"]


def _table_html(html: str) -> str:
    """Return only the inner GFM table, not the surrounding email layout."""
    marker = html.find("table-layout:auto")
    start = html.rfind("<table", 0, marker)
    end = html.find("</table>", marker) + len("</table>")
    return html[start:end]


def test_table_renders_header_and_multiple_rows() -> None:
    """A three-column table renders one header row and every data row."""
    source = (
        "| Name | Age | City |\n"
        "| --- | --- | --- |\n"
        "| Ana | 30 | Cali |\n"
        "| Bob | 40 | Bogota |\n"
    )

    table = _table_html(_render(source))

    assert table.count("<th") == 3
    assert table.count("<td") == 6
    for text in ("Name", "Age", "City", "Ana", "30", "Cali", "Bob", "Bogota"):
        assert text in table
    assert "<mj-table" not in table


def test_table_alignment_follows_separator_row() -> None:
    """``:---`` / ``:---:`` / ``---:`` set left, center and right alignment."""
    source = "| Left | Center | Right |\n" "| :--- | :---: | ---: |\n" "| a | b | c |\n"

    table = _table_html(_render(source))
    compact = table.replace(" ", "")

    assert "text-align:left" in compact
    assert "text-align:center" in compact
    assert "text-align:right" in compact


def test_table_mixed_alignment_leaves_default_column_unstyled() -> None:
    """A column without a separator marker keeps the default alignment."""
    source = "| Plain | Center |\n" "| --- | :---: |\n" "| a | b |\n"

    table = _table_html(_render(source))
    compact = table.replace(" ", "")

    assert "text-align:center" in compact
    assert compact.count("text-align:") == 2  # header + data cell only


def test_table_cells_render_inline_html() -> None:
    """Strong, inline code and links inside cells become real HTML."""
    source = (
        "| Format | Example |\n"
        "| --- | --- |\n"
        "| **bold** | `code` |\n"
        "| [link](https://example.com) | plain |\n"
    )

    table = _table_html(_render(source))

    assert "<strong>bold</strong>" in table
    assert "**bold**" not in table
    assert "<code>code</code>" in table
    assert 'href="https://example.com"' in table
    assert ">link</a>" in table


def test_table_cell_html_is_escaped() -> None:
    """Raw HTML in a cell is escaped text, never injected markup."""
    source = "| Payload |\n| --- |\n| <script>alert(1)</script> |\n"

    table = _table_html(_render(source))

    assert "<script" not in table
    assert "&lt;script&gt;" in table
    assert "alert(1)" in table


def test_table_empty_and_ragged_rows_normalize_to_column_count() -> None:
    """Empty and short rows are padded so every row has the header width."""
    source = "| A | B | C |\n" "| --- | --- | --- |\n" "| 1 |  | 3 |\n" "| 4 |\n"

    table = _table_html(_render(source))

    assert table.count("<td") == 6
    assert re.search(r"<td[^>]*></td>", table) is not None
