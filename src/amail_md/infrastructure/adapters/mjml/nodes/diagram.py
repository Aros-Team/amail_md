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

"""Diagram MJML node: renders the email-safe diagram table in ``<mj-text>``."""

from amail_md.core.models.email_structure.diagram import Diagram
from amail_md.core.services.diagram import render_diagram_html

from ..registry import register_node


@register_node(Diagram)
def render_diagram(element: Diagram) -> str:
    """
    Render a Diagram to a centered MJML ``<mj-text>`` element.

    The table grid and its arrow glyphs are generated from the Mermaid source,
    so no image, SVG or script is ever emitted (ADR-017).

    Args:
        element: The Diagram EmailStructure to render.

    Returns:
        An MJML string with the rendered diagram inside ``<mj-text>``.

    """
    body = render_diagram_html(element.source)
    return f'<mj-text align="center">{body}</mj-text>'
