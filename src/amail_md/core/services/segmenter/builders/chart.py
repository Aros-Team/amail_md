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
Chart builder: converts a ``chart`` GenericToken to a Chart model.

The token is atomic and owns the ordinary block tokens of its body. The body is
segmented recursively and must resolve to exactly one plain list whose items
read ``Label: Value``. Inline Markdown is flattened to plain text before the
first ``:`` splits each item, and the value must parse as a finite,
non-negative float. A body without exactly that list, a task list, an item
without a colon, or an invalid value is not discarded: the builder returns the
parsed body as a :class:`~amail_md.core.models.email_structure.list.List`
fallback, so every authored line stays visible and no ``:::` marker leaks.
"""

from __future__ import annotations

import math

from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.chart import Chart, ChartItem
from amail_md.core.models.email_structure.list import List
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.plaintext.inline import html_to_text

from ..registry import register_builder
from .data_fallback import fallback_list


def _split_item(raw: str) -> ChartItem | None:
    """
    Split one list item into a ChartItem, or return ``None`` when invalid.

    The item is flattened to plain text first, then split at its first ``:``.
    Both halves are trimmed and must be non-empty; the value must parse as a
    finite, non-negative float.

    Args:
        raw: One list item as email-safe inline HTML.

    Returns:
        A ChartItem when the item has a non-empty label and a finite,
        non-negative numeric value, otherwise ``None``.

    """
    label, separator, value = html_to_text(raw).partition(":")
    label = label.strip()
    value = value.strip()
    if not separator or not label or not value:
        return None
    try:
        number = float(value)
    except ValueError:
        return None
    if not math.isfinite(number) or number < 0:
        return None
    return ChartItem(label=label, value=number)


@register_builder("chart")
def build_chart(token: GenericToken) -> EmailStructure:
    """
    Build a Chart from a chart token, or fall back to its parsed List.

    The directive body is segmented recursively. A valid body is exactly one
    plain list (no task items) with a non-empty ``Label: Value`` pair per item;
    inline HTML in each item is flattened to plain text and the value must be a
    finite, non-negative number. An invalid body (no list, extra blocks, task
    items, a missing colon or an invalid value) returns the parsed List instead,
    so content is never dropped and the ``:::`` directive lines never reach the
    output.

    The lazy import avoids a circular dependency: the engine imports the
    builder package at module load, so ``segment`` is resolved at call time.

    Args:
        token: A GenericToken of type ``chart``.

    Returns:
        A Chart instance when the body is valid, otherwise a List fallback.

    """
    from ..engine import segment

    children = segment(token.children)
    if len(children) != 1 or not isinstance(children[0], List):
        return fallback_list(children)
    parsed = children[0]
    if not parsed.items or any(state is not None for state in parsed.task_states):
        return parsed
    items = [_split_item(raw) for raw in parsed.items]
    if any(item is None for item in items):
        return parsed
    chart = Chart(items=[item for item in items if item is not None])
    chart.line = token.line
    chart.column = token.column
    return chart
