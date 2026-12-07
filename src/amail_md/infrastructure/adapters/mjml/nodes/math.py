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

"""MathBlock MJML node: renders display math to a centered ``<mj-text>``."""

from amail_md.core.models.email_structure.math import MathBlock
from amail_md.core.services.math import render_math_html

from ..registry import register_node


@register_node(MathBlock)
def render_math_block(element: MathBlock) -> str:
    """
    Render a MathBlock to a centered MJML ``<mj-text>`` element.

    The display wrapper and its email-safe content are generated from the TeX
    source, so no image, SVG, MathML or script is ever emitted (ADR-017). Body
    type and color come from the theme ``mj-all`` attributes.

    Args:
        element: The MathBlock EmailStructure to render.

    Returns:
        An MJML string with the rendered display math inside ``<mj-text>``.

    """
    body = render_math_html(element.tex, display=True)
    return f'<mj-text align="center">{body}</mj-text>'
