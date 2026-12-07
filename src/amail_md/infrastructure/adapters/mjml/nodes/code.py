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

"""Code MJML node: renders Code EmailStructure to ``<mj-text>``."""

import html

from amail_md.core.models.email_structure.code import Code
from amail_md.infrastructure.adapters.highlight import highlight

from ..registry import register_node
from ..theme_context import current_theme


@register_node(Code)
def render_code(element: Code) -> str:
    """
    Render a Code block to a themed MJML ``<mj-text>`` element.

    Syntax highlighting is attempted through the optional Pygments extra.
    Highlighted output carries inline styles only. When the language is unset,
    unsupported, or Pygments is unavailable, the code is HTML-escaped and
    rendered as a plain ``<pre><code>`` block.

    The active theme supplies ``code_background``, the box radius, the body
    type and the padding. The inner ``<pre>`` margin is removed by the theme
    stylesheet, so the ``<pre><code>`` markup itself stays email-safe.

    Args:
        element: The Code EmailStructure to render.

    Returns:
        An MJML string ``<mj-text ...><pre><code>...</code></pre></mj-text>``.

    """
    theme = current_theme()
    highlighted, _warning = highlight(element.code, element.language)
    body = highlighted if highlighted is not None else html.escape(element.code)
    lang_attr = (
        f' class="{html.escape(element.language, quote=True)}"'
        if element.language
        else ""
    )
    attrs = (
        f'container-background-color="{theme.code_background}" '
        f'border-radius="{theme.border_radius}" '
        f'color="{theme.text_color}" font-size="{theme.font_size}" '
        f'line-height="{theme.line_height}" padding="16px"'
    )
    return f"<mj-text {attrs}><pre><code{lang_attr}>{body}</code></pre></mj-text>"
