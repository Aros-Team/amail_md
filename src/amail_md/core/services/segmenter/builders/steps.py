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
Steps builder: converts a ``steps`` GenericToken to a Steps model.

The token is atomic and owns the ordinary block tokens of its body. The body is
segmented recursively and must resolve to exactly one GFM task list. Checked
items become ``done``, the first unchecked item becomes ``current`` and the
remaining unchecked items become ``pending``. Inline Markdown is flattened to
plain text. A mixed or non-task list, extra blocks, or an empty body is not
discarded: the builder returns the parsed body as a
:class:`~amail_md.core.models.email_structure.list.List` fallback, so every
authored line stays visible and no ``:::`` marker leaks.
"""

from __future__ import annotations

from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.list import List
from amail_md.core.models.email_structure.steps import StepItem, Steps
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.plaintext.inline import html_to_text

from ..registry import register_builder
from .data_fallback import fallback_list


def _state(checked: bool, current_seen: bool) -> tuple[str, bool]:
    """
    Derive the tracker state for one task item.

    Args:
        checked: Whether the task item is checked.
        current_seen: Whether an earlier unchecked item already became current.

    Returns:
        A ``(state, current_seen)`` pair. An unchecked item after the first
        becomes ``pending``; the first unchecked item becomes ``current``.

    """
    if checked:
        return "done", current_seen
    if current_seen:
        return "pending", True
    return "current", True


@register_builder("steps")
def build_steps(token: GenericToken) -> EmailStructure:
    """
    Build a Steps from a steps token, or fall back to its parsed List.

    The directive body is segmented recursively and must resolve to one list
    whose items are all GFM task items; any ``None`` task state means the list
    is mixed and invalid. Checked items map to ``done``, the first unchecked
    item to ``current`` and later unchecked items to ``pending``. Item text is
    flattened from inline HTML to plain text. Invalid bodies return the parsed
    List so content is never dropped and the ``:::`` lines never leak.

    The lazy import avoids a circular dependency: the engine imports the
    builder package at module load, so ``segment`` is resolved at call time.

    Args:
        token: A GenericToken of type ``steps``.

    Returns:
        A Steps instance when the body is a valid task list, otherwise a List
        fallback.

    """
    from ..engine import segment

    children = segment(token.children)
    if len(children) != 1 or not isinstance(children[0], List):
        return fallback_list(children)
    parsed = children[0]
    if not parsed.items or any(state is None for state in parsed.task_states):
        return parsed
    current_seen = False
    items: list[StepItem] = []
    for raw, checked in zip(parsed.items, parsed.task_states, strict=True):
        state, current_seen = _state(bool(checked), current_seen)
        items.append(StepItem(text=html_to_text(raw).strip(), state=state))
    steps = Steps(items=items)
    steps.line = token.line
    steps.column = token.column
    return steps
