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

"""Chart data component models."""

from dataclasses import dataclass, field

from .base import EmailStructure


@dataclass(frozen=True)
class ChartItem:
    """
    One immutable chart bar with a plain-text label and a numeric value.

    The builder flattens each ``- Label: Value`` item to plain text, splits it
    at the first ``:`` and parses the value as a finite, non-negative float.
    The label carries no HTML, so the renderer escapes it before emitting
    markup.

    Attributes:
        label: Human-readable bar label, as plain text.
        value: Non-negative numeric value used to scale the bar.

    """

    label: str
    value: float


@dataclass
class Chart(EmailStructure):
    """
    Atomic ``chart`` data component rendered as horizontal proportional bars.

    A ``chart`` block is written as a ``::: chart`` directive whose body is one
    plain list of ``Label: Value`` items. It renders inside ``<mj-text>`` as a
    ``role="presentation"`` HTML table, never as a section, image or SVG, so it
    may live at the top level or inside a card, callout or column cell. When the
    body or an item is invalid, the builder returns the parsed
    :class:`~amail_md.core.models.email_structure.list.List` fallback instead,
    so no content is dropped and no ``:::`` marker leaks.

    Attributes:
        items: Chart bars in source order.

    """

    items: list[ChartItem] = field(default_factory=list)
