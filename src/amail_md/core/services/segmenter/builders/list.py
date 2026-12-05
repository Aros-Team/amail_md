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

"""List builder: converts GenericToken to List EmailStructure."""

from amail_md.core.models.email_structure.list import List
from amail_md.core.ports.generic_token import GenericToken

from ..inline import serialize_inline
from ..registry import register_builder


def _task_state(item: GenericToken) -> bool | None:
    """
    Read the task checkbox state carried by a ``list_item_open`` token.

    A task item is marked with ``class="task-list-item"`` and carries
    ``checked="true"|"false"``; a normal item carries neither, which maps to
    ``None``.

    Args:
        item: A ``list_item_open`` token.

    Returns:
        ``True`` when checked, ``False`` when unchecked, ``None`` for a normal
        item.

    """
    if "task-list-item" not in item.attrs.get("class", ""):
        return None
    return item.attrs.get("checked") == "true"


def _item_text(tokens: list[GenericToken], task: bool) -> str:
    """
    Extract the email-safe inline HTML for one list item.

    Walks the item's inner tokens for the ``inline`` sibling and serializes
    its children (ADR-012). Falls back to a ``paragraph_open`` content for
    synthetic tokens that only carry text. Task item text is left-stripped
    because the markdown-it tasklist plugin leaves a leading space after
    removing its checkbox input, which comrak does not; stripping keeps both
    parsers identical.

    Args:
        tokens: Inner tokens of the item.
        task: Whether the item is a task item.

    Returns:
        The item text as email-safe inline HTML.

    """
    inline = next((token for token in tokens if token.type == "inline"), None)
    if inline is not None:
        text = serialize_inline(inline.children)
    else:
        parts = [
            token.content
            for token in tokens
            if token.type == "paragraph_open" and token.content
        ]
        text = " ".join(parts)
    return text.lstrip() if task else text


def _extract_items(
    token: GenericToken,
) -> tuple[list[str], list[bool | None]]:
    """
    Extract item text and task state from list token children.

    Walks the flat children, grouping the tokens between each
    ``list_item_open`` and ``list_item_close``.

    Args:
        token: A GenericToken of type bullet_list_open or ordered_list_open.

    Returns:
        A ``(items, task_states)`` pair with one entry per list item.

    """
    items: list[str] = []
    task_states: list[bool | None] = []
    current: list[GenericToken] = []
    state: bool | None = None
    in_item = False
    for child in token.children:
        if child.type == "list_item_open":
            in_item = True
            current = []
            state = _task_state(child)
        elif child.type == "list_item_close":
            in_item = False
            items.append(_item_text(current, state is not None))
            task_states.append(state)
            current = []
            state = None
        elif in_item:
            current.append(child)
    return items, task_states


def build_list(token: GenericToken) -> List:
    """
    Build a List from a bullet_list_open or ordered_list_open token.

    Args:
        token: A GenericToken of type ``bullet_list_open`` or ``ordered_list_open``.

    Returns:
        A List EmailStructure instance.

    """
    ordered = token.type == "ordered_list_open"
    items, task_states = _extract_items(token)
    return List(items=items, ordered=ordered, task_states=task_states)


@register_builder("bullet_list_open")
def build_bullet_list(token: GenericToken) -> List:
    """Build a List from a bullet_list_open token (registered builder)."""
    return build_list(token)


@register_builder("ordered_list_open")
def build_ordered_list(token: GenericToken) -> List:
    """Build a List from an ordered_list_open token (registered builder)."""
    return build_list(token)
