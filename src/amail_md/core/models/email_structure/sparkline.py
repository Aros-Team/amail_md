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

"""Sparkline data component model and glyph normalization."""

from dataclasses import dataclass, field

from .base import EmailStructure

#: Eight Unicode block glyphs, from the lowest to the highest level.
SPARKLINE_BLOCKS = "▁▂▃▄▅▆▇█"

#: Middle block glyph used when a series has no range.
SPARKLINE_MIDDLE = SPARKLINE_BLOCKS[(len(SPARKLINE_BLOCKS) - 1) // 2]


def sparkline_glyphs(values: list[float]) -> str:
    """
    Map a numeric series to its eight-level Unicode block run.

    Values are normalized between the series minimum and maximum with
    ``index = round((value - min) / (max - min) * 7)``, so the minimum maps to
    ``▁`` and the maximum to ``█``. A series whose values are all equal has no
    range, so every glyph is the middle block ``▄``. An empty series produces
    an empty string. Both renderers share this helper so the HTML and plaintext
    trends always agree.

    Args:
        values: Finite numeric series in source order.

    Returns:
        One block glyph per value, in source order.

    """
    if not values:
        return ""
    lowest = min(values)
    highest = max(values)
    if highest == lowest:
        return SPARKLINE_MIDDLE * len(values)
    span = highest - lowest
    last_index = len(SPARKLINE_BLOCKS) - 1
    return "".join(
        SPARKLINE_BLOCKS[round((value - lowest) / span * last_index)]
        for value in values
    )


@dataclass
class Sparkline(EmailStructure):
    """
    Atomic ``sparkline`` data component rendered as a compact glyph run.

    A ``sparkline`` block is written as a ``::: sparkline`` directive whose body
    is one plain list with at least one numeric item. It renders inside
    ``<mj-text>`` as Unicode block glyphs, never as a section, image or SVG, so
    it may live at the top level or inside a card, callout or column cell. When
    the body or an item is invalid, the builder returns the parsed
    :class:`~amail_md.core.models.email_structure.list.List` fallback instead,
    so no content is dropped and no ``:::`` marker leaks.

    Attributes:
        values: Finite numeric series in source order. Negative and zero
            values are allowed.

    """

    values: list[float] = field(default_factory=list)
