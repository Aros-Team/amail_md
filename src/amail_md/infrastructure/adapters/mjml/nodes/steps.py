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

"""Steps MJML node: renders Steps as a themed text-glyph tracker."""

from __future__ import annotations

from html import escape

from amail_md.core.models.email_structure.steps import StepItem, Steps
from amail_md.core.models.theme import Theme

from ..registry import register_node
from ..theme_context import current_theme

#: Text glyph and accessible label for each tracker state.
_STEP_MARKERS: dict[str, tuple[str, str]] = {
    "done": ("✓", "Done"),
    "current": ("→", "Current"),
    "pending": ("○", "Pending"),
}


def _colors(state: str, theme: Theme) -> tuple[str, str, str]:
    """
    Return the marker color, label color and weight for one state.

    Args:
        state: ``done``, ``current`` or ``pending``.
        theme: Active theme supplying the semantic colors.

    Returns:
        A ``(marker_color, label_color, font_weight)`` tuple; ``font_weight``
        is an empty string unless the current step is bold.

    """
    if state == "current":
        return theme.accent_color, theme.accent_color, "font-weight:600;"
    if state == "pending":
        return theme.muted_color, theme.text_color, ""
    return theme.accent_color, theme.muted_color, ""


def _row(item: StepItem, theme: Theme) -> str:
    """
    Render one step as an email-safe table row.

    Args:
        item: The step text and state.
        theme: Active theme supplying typography, padding and colors.

    Returns:
        A ``<tr>`` fragment with an accessible text marker and the step label.

    """
    glyph, label = _STEP_MARKERS[item.state]
    marker_color, text_color, weight = _colors(item.state, theme)
    base = (
        f"font-size:{theme.font_size};"
        f"line-height:{theme.line_height};"
        f"padding:{theme.table_cell_padding};"
    )
    return (
        "<tr>"
        f'<td style="width:24px;vertical-align:top;{base}'
        f'color:{marker_color};"><span role="img" aria-label="{label}">'
        f"{glyph}</span></td>"
        f'<td style="vertical-align:top;{base}{weight}color:{text_color};">'
        f"{escape(item.text)}</td>"
        "</tr>"
    )


@register_node(Steps)
def render_steps(element: Steps) -> str:
    """
    Render a Steps to a themed ``<mj-text>`` step tracker.

    The tracker is a ``role="presentation"`` HTML table with one row per step.
    Done rows use ``✓`` in ``accent_color`` with a ``muted_color`` label,
    current rows use ``→`` and a bold label in ``accent_color``, and pending
    rows use ``○`` in ``muted_color`` with a ``text_color`` label. Rows take
    ``font_size``, ``line_height`` and ``table_cell_padding`` from the theme.
    No image, SVG or icon font is used.

    Args:
        element: The Steps EmailStructure to render.

    Returns:
        An MJML ``<mj-text>`` string wrapping the tracker table.

    """
    theme = current_theme()
    rows = "".join(_row(item, theme) for item in element.items)
    return (
        '<mj-text><table role="presentation" width="100%" cellpadding="0" '
        'cellspacing="0" border="0" '
        'style="border-collapse:collapse;width:100%;">'
        f"{rows}</table></mj-text>"
    )
