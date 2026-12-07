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

"""Heading MJML node: renders Heading EmailStructure to ``<mj-text>``."""

from amail_md.core.models.email_structure.heading import Heading

from ..registry import register_node
from ..theme_context import current_theme


@register_node(Heading)
def render_heading(element: Heading) -> str:
    """
    Render a Heading to a themed MJML ``<mj-text>`` element.

    ``element.text`` already holds escaped, email-safe inline HTML (ADR-012),
    so it is inserted verbatim: re-escaping here would corrupt the allowed
    tags and turn ``&lt;`` into ``&amp;lt;``.

    The active theme supplies the heading color, the per-level size and font
    family, ``heading_line_height``, the bold flag and the ``block_spacing``
    bottom rhythm. ``mj-style`` removes the default ``hN`` margin so the
    rhythm comes from the ``mj-text`` padding only.

    Args:
        element: The Heading EmailStructure to render.

    Returns:
        An MJML string ``<mj-text ...><hN>text</hN></mj-text>``.

    """
    theme = current_theme()
    tag = f"h{element.level}"
    size = getattr(theme, f"h{element.level}_size")
    font_family = getattr(theme, f"h{element.level}_font_family")
    weight = "bold" if theme.headings_bold else "normal"
    attrs = (
        f'color="{theme.heading_color}" font-family="{font_family}" '
        f'font-size="{size}" font-weight="{weight}" '
        f'line-height="{theme.heading_line_height}" '
        f'padding="0 0 {theme.block_spacing} 0"'
    )
    return f"<mj-text {attrs}><{tag}>{element.text}</{tag}></mj-text>"
