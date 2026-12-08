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

"""Chart MJML node: renders Chart as themed, proportional email-safe bars."""

from __future__ import annotations

import math
from html import escape

from amail_md.core.models.email_structure.chart import Chart, ChartItem
from amail_md.core.models.theme import Theme

from ..registry import register_node
from ..theme_context import current_theme

#: Percentage of the row width taken by the label, track and value cells.
_LABEL_WIDTH = "30%"
_TRACK_WIDTH = "55%"
_VALUE_WIDTH = "15%"

#: Height of the track and of the bar inside it.
_BAR_HEIGHT = "10px"


def _format_value(value: float) -> str:
    """
    Format a chart value without a trailing ``.0`` for integral numbers.

    Args:
        value: Finite numeric chart value.

    Returns:
        ``420`` for ``420.0`` and ``2.1`` for ``2.1``.

    """
    return str(int(value)) if value.is_integer() else f"{value:g}"


def _percent(value: float, maximum: float) -> str:
    """
    Return the bar width as a percentage of the series maximum.

    A zero value, a non-positive maximum or a non-finite input yields ``0%``,
    so an all-zero series draws empty bars and never divides by zero.

    Args:
        value: Bar value.
        maximum: Largest value in the series.

    Returns:
        A CSS percentage such as ``100%`` or ``61.9%``.

    """
    if not math.isfinite(value) or not math.isfinite(maximum):
        return "0%"
    if value <= 0 or maximum <= 0:
        return "0%"
    percent = value / maximum * 100
    return f"{percent:.2f}".rstrip("0").rstrip(".") + "%"


def _bar(percent: str, theme: Theme) -> str:
    """
    Render the accent bar table for one non-empty width.

    Args:
        percent: Bar width percentage.
        theme: Active theme supplying the accent color.

    Returns:
        A nested bar table, or ``""`` when the width is zero.

    """
    if percent == "0%":
        return ""
    return (
        f'<table role="presentation" width="{percent}" cellpadding="0" '
        f'cellspacing="0" border="0" '
        f'style="border-collapse:collapse;width:{percent};">'
        f'<tr><td style="background:{theme.accent_color};height:{_BAR_HEIGHT};'
        f'font-size:0;line-height:0;">&nbsp;</td></tr></table>'
    )


def _row(item: ChartItem, maximum: float, theme: Theme) -> str:
    """
    Render one chart item as a label, track and value row.

    Args:
        item: The bar label and value.
        maximum: Largest value in the series.
        theme: Active theme supplying colors, padding and typography.

    Returns:
        A ``<tr>`` fragment with the escaped label, scaled track bar and value.

    """
    percent = _percent(item.value, maximum)
    padding = theme.table_cell_padding
    return (
        "<tr>"
        f'<td style="width:{_LABEL_WIDTH};vertical-align:middle;padding:{padding};'
        f"font-size:{theme.font_size};color:{theme.muted_color};overflow:hidden;"
        f'text-overflow:ellipsis;white-space:nowrap;">{escape(item.label)}</td>'
        f'<td style="width:{_TRACK_WIDTH};vertical-align:middle;padding:{padding};">'
        f'<div style="background:{theme.table_header_background};'
        f"border:1px solid {theme.border_color};"
        f"border-radius:{theme.border_radius};height:{_BAR_HEIGHT};"
        f'overflow:hidden;">{_bar(percent, theme)}</div></td>'
        f'<td style="width:{_VALUE_WIDTH};vertical-align:middle;padding:{padding};'
        f"text-align:right;font-size:{theme.font_size};"
        f'color:{theme.text_color};">{escape(_format_value(item.value))}</td>'
        "</tr>"
    )


@register_node(Chart)
def render_chart(element: Chart) -> str:
    """
    Render a Chart to a themed ``<mj-text>`` proportional bar table.

    The output is a ``role="presentation"`` HTML table at full width with one
    row per item and three cells: the label (~30%) in ``muted_color`` with CSS
    ellipsis, a track (~55%) in ``table_header_background`` with a ``1px solid``
    ``border_color`` edge, and the value (~15%) right-aligned in ``text_color``.
    The bar inside the track is ``accent_color``, ``10px`` high and as wide as
    the item's percentage of the series maximum. A zero value, or a series whose
    values are all zero, draws an empty bar and never divides by zero. Padding
    and typography come from the theme. No image, SVG or external asset is used.

    Args:
        element: The Chart EmailStructure to render.

    Returns:
        An MJML ``<mj-text>`` string wrapping the bar table.

    """
    theme = current_theme()
    maximum = max((item.value for item in element.items), default=0.0)
    rows = "".join(_row(item, maximum, theme) for item in element.items)
    return (
        '<mj-text><table role="presentation" width="100%" cellpadding="0" '
        'cellspacing="0" border="0" '
        'style="border-collapse:collapse;width:100%;">'
        f"{rows}</table></mj-text>"
    )
