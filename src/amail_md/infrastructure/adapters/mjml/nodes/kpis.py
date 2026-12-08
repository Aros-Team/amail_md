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

"""Kpis MJML node: renders Kpis as themed email-safe tiles."""

from __future__ import annotations

from html import escape

from amail_md.core.models.email_structure.kpis import KpiItem, Kpis
from amail_md.core.models.theme import Theme

from ..registry import register_node
from ..theme_context import current_theme

_MAX_COLUMNS = 3
_TILE_GAP = "6px"


def _cell_width(count: int) -> str:
    """
    Return the percentage width for a tile in a grid of ``count`` items.

    Args:
        count: Total number of KPI items.

    Returns:
        ``100%`` for one item, ``50%`` for two and ``33.33%`` for three or
        more, so a partial last row keeps the same grid rhythm.

    """
    if count <= 1:
        return "100%"
    if count == 2:
        return "50%"
    return "33.33%"


def _tile(item: KpiItem, width: str, theme: Theme) -> str:
    """
    Render one KPI as an email-safe table cell with an inner surface.

    Args:
        item: The KPI label/value pair.
        width: Percentage width for the cell.
        theme: Active theme supplying the tile colors and radius.

    Returns:
        A ``<td>`` fragment with an escaped value and label.

    """
    value = escape(item.value)
    label = escape(item.label)
    return (
        f'<td style="vertical-align:top;width:{width};padding:{_TILE_GAP};">'
        f'<div style="background:{theme.table_header_background};'
        f"border:1px solid {theme.border_color};"
        f'border-radius:{theme.border_radius};padding:12px;">'
        f'<div style="font-size:24px;font-weight:700;line-height:1.2;'
        f"white-space:nowrap;letter-spacing:-0.2px;"
        f'color:{theme.accent_color};">{value}</div>'
        f'<div style="font-size:13px;line-height:1.4;color:{theme.muted_color};'
        f'margin-top:4px;">{label}</div>'
        "</div></td>"
    )


@register_node(Kpis)
def render_kpis(element: Kpis) -> str:
    """
    Render a Kpis to a themed ``<mj-text>`` tile grid.

    The output is a ``role="presentation"`` HTML table at full width, with
    items laid out in rows of at most three. Each tile uses
    ``table_header_background``, ``border_color``, ``border_radius`` and 12px
    inner padding; the value is 24px/700 in ``accent_color`` with
    ``white-space:nowrap`` and a slight negative letter-spacing so money values
    stay on one line, and the label is a 13px caption in ``muted_color``. No
    image, SVG or external asset is used.

    Args:
        element: The Kpis EmailStructure to render.

    Returns:
        An MJML ``<mj-text>`` string wrapping the tile table.

    """
    theme = current_theme()
    width = _cell_width(len(element.items))
    rows: list[str] = []
    for start in range(0, len(element.items), _MAX_COLUMNS):
        cells = "".join(
            _tile(item, width, theme)
            for item in element.items[start : start + _MAX_COLUMNS]
        )
        rows.append(f"<tr>{cells}</tr>")
    return (
        '<mj-text><table role="presentation" width="100%" cellpadding="0" '
        'cellspacing="0" border="0" '
        'style="border-collapse:collapse;width:100%;">'
        f'{"".join(rows)}</table></mj-text>'
    )
