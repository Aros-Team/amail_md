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

"""KPI data component models."""

from dataclasses import dataclass, field

from .base import EmailStructure


@dataclass(frozen=True)
class KpiItem:
    """
    One immutable KPI label/value pair.

    The segmenter splits each ``- Label: Value`` item at its first ``:``,
    trims both halves and flattens inline Markdown to plain text. Neither value
    carries HTML, so the renderer escapes both before emitting markup.

    Attributes:
        label: Human-readable metric name, as plain text.
        value: Metric value as authored, as plain text.

    """

    label: str
    value: str


@dataclass
class Kpis(EmailStructure):
    """
    Atomic ``kpis`` data component rendered as email-safe metric tiles.

    A ``kpis`` block is written as a ``::: kpis`` directive whose body is one
    plain list of ``Label: Value`` items. It renders inside ``<mj-text>`` as a
    ``role="presentation"`` HTML table, never as a section or an image, so it
    may live at the top level without nesting MJML sections.

    Attributes:
        items: KPI items in source order.

    """

    items: list[KpiItem] = field(default_factory=list)
