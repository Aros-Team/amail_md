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

"""Card MJML node: renders a Card to a themed section-level ``<mj-section>``."""

from __future__ import annotations

from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.card import Card

from ..registry import RENDER_REGISTRY, register_node
from ..theme_context import current_theme


@register_node(Card)
def render_card(element: Card) -> str:
    """
    Render a Card to an MJML ``<mj-section>`` section-level surface.

    The section carries the Theme v2 ``surface_color`` background, a
    ``1px solid`` border in ``border_color``, ``content_radius`` and
    ``card_padding``. Using the dedicated ``card_padding`` (24px) rather than
    ``content_padding`` (32px) keeps a card nested inside the outer content
    wrapper from doubling the outer gap. The card renders as a section rather
    than loose content because it groups several blocks inside one visually
    distinct surface.

    Children render through the shared MJML registry in source order, so a
    heading, paragraph, list, table, button, image and so on keep their real
    nodes; they are never stringified into ``<mj-text>``.

    Args:
        element: The Card EmailStructure to render.

    Returns:
        An MJML ``<mj-section><mj-column>...</mj-column></mj-section>`` string.

    Raises:
        NotImplementedError: If a child type has no registered renderer.

    """
    theme = current_theme()
    children = render_children(element.children)
    return (
        f'<mj-section background-color="{theme.surface_color}" '
        f'border="1px solid {theme.border_color}" '
        f'border-radius="{theme.content_radius}" '
        f'padding="{theme.card_padding}">'
        f"<mj-column>{children}</mj-column>"
        "</mj-section>"
    )


def render_children(children: list[EmailStructure]) -> str:
    """
    Render a list of child elements through the shared MJML registry.

    Args:
        children: EmailStructure children in source order.

    Returns:
        Concatenated MJML fragments for every child.

    Raises:
        NotImplementedError: If a child type has no registered renderer.

    """
    return "".join(_render_child(child) for child in children)


def _render_child(child: EmailStructure) -> str:
    """
    Render one child element through the shared MJML registry.

    Args:
        child: The EmailStructure child to render.

    Returns:
        The child's MJML fragment.

    Raises:
        NotImplementedError: If the child type has no registered renderer.

    """
    model_type = type(child)
    renderer = RENDER_REGISTRY.get(model_type)
    if renderer is None:
        raise NotImplementedError(
            f"No MJML renderer registered for {model_type.__name__}"
        )
    return renderer(child)
