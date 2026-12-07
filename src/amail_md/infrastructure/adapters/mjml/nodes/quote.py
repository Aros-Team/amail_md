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

"""Quote MJML node: renders Quote EmailStructure to ``<mj-text>``."""

from amail_md.core.models.email_structure.quote import Quote

from ..registry import register_node
from ..theme_context import current_theme


@register_node(Quote)
def render_quote(element: Quote) -> str:
    """
    Render a Quote as a themed callout in an MJML ``<mj-text>`` element.

    The active theme supplies the callout background, the left accent border,
    the box radius and the body type. The styles live on the inner
    ``<blockquote>`` because mrml does not forward ``background-color`` or
    ``border-left`` from ``mj-text`` to the compiled HTML; the ``<mj-text>``
    only owns the bottom rhythm. The blockquote margin is removed so the
    callout padding is the only spacing.

    Args:
        element: The Quote EmailStructure to render.

    Returns:
        An MJML string with the themed callout and ``<blockquote>`` text.

    """
    theme = current_theme()
    style = (
        f"margin:0;padding:16px 20px;background:{theme.quote_background};"
        f"border-left:4px solid {theme.quote_border_color};"
        f"border-radius:{theme.border_radius};"
    )
    return (
        f'<mj-text padding="0 0 {theme.block_spacing} 0">'
        f'<blockquote style="{style}">{element.text}</blockquote>'
        "</mj-text>"
    )
