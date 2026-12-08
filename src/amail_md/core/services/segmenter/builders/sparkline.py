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
Sparkline builder: converts a ``sparkline`` GenericToken to a Sparkline model.

The token is atomic and owns the ordinary block tokens of its body. The body is
segmented recursively and must resolve to exactly one plain list with at least
one item, where every item parses as a finite float. Negative and zero values
are allowed. A body without exactly that list, a task list, an empty body, or a
non-numeric item is not discarded: the builder returns the parsed body as a
:class:`~amail_md.core.models.email_structure.list.List` fallback, so every
authored line stays visible and no ``:::` marker leaks.
"""

from __future__ import annotations

import math

from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.list import List
from amail_md.core.models.email_structure.sparkline import Sparkline
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.plaintext.inline import html_to_text

from ..registry import register_builder
from .data_fallback import fallback_list


def _parse_value(raw: str) -> float | None:
    """
    Parse one list item as a finite float, or return ``None`` when invalid.

    Args:
        raw: One list item as email-safe inline HTML.

    Returns:
        The finite float value, or ``None`` when the item is blank, non-numeric
        or not finite.

    """
    text = html_to_text(raw).strip()
    if not text:
        return None
    try:
        value = float(text)
    except ValueError:
        return None
    return value if math.isfinite(value) else None


@register_builder("sparkline")
def build_sparkline(token: GenericToken) -> EmailStructure:
    """
    Build a Sparkline from a sparkline token, or fall back to its parsed List.

    The directive body is segmented recursively and must resolve to one plain
    list (no task items) with at least one item; every item must parse as a
    finite number after trimming. Negative and zero values are valid points.
    An invalid body (no list, an empty body, extra blocks, task items or a
    non-numeric value) returns the parsed List instead, so content is never
    dropped and the ``:::`` directive lines never reach the output.

    The lazy import avoids a circular dependency: the engine imports the
    builder package at module load, so ``segment`` is resolved at call time.

    Args:
        token: A GenericToken of type ``sparkline``.

    Returns:
        A Sparkline instance when the body is a valid numeric list, otherwise a
        List fallback.

    """
    from ..engine import segment

    children = segment(token.children)
    if len(children) != 1 or not isinstance(children[0], List):
        return fallback_list(children)
    parsed = children[0]
    if not parsed.items or any(state is not None for state in parsed.task_states):
        return parsed
    values = [_parse_value(raw) for raw in parsed.items]
    if any(value is None for value in values):
        return parsed
    sparkline = Sparkline(values=[value for value in values if value is not None])
    sparkline.line = token.line
    sparkline.column = token.column
    return sparkline
