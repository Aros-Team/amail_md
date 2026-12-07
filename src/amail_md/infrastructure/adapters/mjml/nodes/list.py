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

"""List MJML node: renders List EmailStructure to ``<mj-text>``."""

from amail_md.core.models.email_structure.list import List

from ..registry import register_node

_CHECKED_GLYPH = "☑"
_UNCHECKED_GLYPH = "☐"


def _marker(state: bool | None) -> str:
    """
    Render the checkbox glyph for a task item.

    Checkboxes are text glyphs with accessible labels, never ``<input>`` or
    images: email clients strip form controls and block remote images.

    Args:
        state: ``True`` checked, ``False`` unchecked, ``None`` for normal item.

    Returns:
        A glyph span followed by a space, or an empty string for normal items.

    """
    if state is True:
        return f'<span role="img" aria-label="Done">{_CHECKED_GLYPH}</span> '
    if state is False:
        return f'<span role="img" aria-label="Not done">{_UNCHECKED_GLYPH}</span> '
    return ""


def _states(element: List) -> list[bool | None]:
    """
    Align the task states with the item list.

    Args:
        element: The List being rendered.

    Returns:
        One state per item, padded with ``None`` when ``task_states`` is
        absent or shorter than ``items``.

    """
    states = list(element.task_states)
    if len(states) < len(element.items):
        states.extend([None] * (len(element.items) - len(states)))
    return states


@register_node(List)
def render_list(element: List) -> str:
    """
    Render a List to an MJML ``<mj-text>`` element.

    Task items get a glyph checkbox cell before their text; normal items keep
    their inline HTML unchanged. Body type and bottom rhythm come from the
    theme ``mj-all`` attributes and stylesheet.

    Args:
        element: The List EmailStructure to render.

    Returns:
        An MJML string ``<mj-text><ul>...</ul></mj-text>`` or
        ``<mj-text><ol>...</ol></mj-text>``.

    """
    tag = "ol" if element.ordered else "ul"
    items_html = "".join(
        f"<li>{_marker(state)}{item}</li>"
        for item, state in zip(element.items, _states(element), strict=False)
    )
    return f"<mj-text><{tag}>{items_html}</{tag}></mj-text>"
