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

"""Sparkline MJML node: renders Sparkline as an accessible Unicode glyph run."""

from __future__ import annotations

from html import escape

from amail_md.core.models.email_structure.sparkline import (
    Sparkline,
    sparkline_glyphs,
)

from ..registry import register_node
from ..theme_context import current_theme

#: En dash (U+2013) separating the sparkline range endpoints.
_EN_DASH = "\u2013"


def _format_number(value: float) -> str:
    """
    Format a series endpoint without a trailing ``.0`` for integral numbers.

    Args:
        value: Finite numeric endpoint.

    Returns:
        ``12`` for ``12.0`` and ``1.5`` for ``1.5``.

    """
    return str(int(value)) if value.is_integer() else f"{value:g}"


def _range_text(lowest: float, highest: float) -> str:
    """
    Render the visible ``min-max`` range caption.

    Args:
        lowest: Series minimum.
        highest: Series maximum.

    Returns:
        The range joined by an en dash (U+2013).

    """
    return f"{_format_number(lowest)}{_EN_DASH}{_format_number(highest)}"


@register_node(Sparkline)
def render_sparkline(element: Sparkline) -> str:
    """
    Render a Sparkline to a themed, accessible ``<mj-text>`` glyph run.

    One block glyph per value is drawn from the eight-level set
    ``▁▂▃▄▅▆▇█`` in ``accent_color``; values are normalized between the series
    minimum and maximum, and equal values render the middle block ``▄``. The
    run is wrapped in a ``role="img"`` span whose ``aria-label`` lists the
    values and the ``min-max`` range, followed by a visible range caption in
    ``muted_color``. No image, SVG or chart library is used.

    Args:
        element: The Sparkline EmailStructure to render.

    Returns:
        An MJML ``<mj-text>`` string with the glyph run and range caption.

    """
    theme = current_theme()
    values = element.values
    if not values:
        return "<mj-text></mj-text>"
    lowest = min(values)
    highest = max(values)
    values_text = ", ".join(_format_number(value) for value in values)
    aria = (
        f"Sparkline of {values_text}; range "
        f"{_format_number(lowest)} to {_format_number(highest)}"
    )
    return (
        "<mj-text>"
        f'<span role="img" aria-label="{escape(aria)}" '
        f'style="color:{theme.accent_color};font-size:20px;'
        f'letter-spacing:1px;">{sparkline_glyphs(values)}</span> '
        f'<span style="color:{theme.muted_color};font-size:13px;">'
        f"{_range_text(lowest, highest)}</span>"
        "</mj-text>"
    )
