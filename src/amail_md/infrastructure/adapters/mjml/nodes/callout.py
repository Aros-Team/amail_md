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

"""Callout MJML node: renders a Callout to a tinted section-level section."""

from __future__ import annotations

from amail_md.core.models.email_structure.callout import Callout

from ..registry import register_node
from ..theme_context import current_theme
from .card import render_children

#: Neutral ``info`` background; its border follows the theme accent.
INFO_BACKGROUND = "#F8FAFC"

#: Fixed semantic palette for the non-info variants: ``(background, border)``.
SEMANTIC_PALETTES: dict[str, tuple[str, str]] = {
    "success": ("#ECFDF5", "#047857"),
    "warning": ("#FFFBEB", "#B45309"),
    "error": ("#FEF2F2", "#B91C1C"),
}


@register_node(Callout)
def render_callout(element: Callout) -> str:
    """
    Render a Callout to a tinted MJML ``<mj-section>`` with a left accent.

    The ``info`` variant is theme-integrated: a neutral ``#F8FAFC`` background
    and a left border in the document ``accent_color``. The ``success``
    (``#ECFDF5`` / ``#047857``), ``warning`` (``#FFFBEB`` / ``#B45309``) and
    ``error`` (``#FEF2F2`` / ``#B91C1C``) variants keep a fixed semantic
    palette. Content padding comes from the theme ``content_padding``.

    mrml forwards ``border-left`` from ``mj-section`` to the compiled inner
    table cell, so the 4px accent is a real supported attribute rather than a
    fallback. Body text uses the theme ``text_color`` through the global
    ``mj-all`` attributes; ``mj-section`` does not forward a per-section
    ``color``, so no explicit text color is set here.

    Children render through the shared MJML registry in source order, with no
    decorative images, SVG or external assets.

    Args:
        element: The Callout EmailStructure to render.

    Returns:
        An MJML ``<mj-section><mj-column>...</mj-column></mj-section>`` string.

    Raises:
        NotImplementedError: If a child type has no registered renderer.

    """
    theme = current_theme()
    background, accent = SEMANTIC_PALETTES.get(
        element.variant, (INFO_BACKGROUND, theme.accent_color)
    )
    children = render_children(element.children)
    return (
        f'<mj-section background-color="{background}" '
        f'border-left="4px solid {accent}" '
        f'padding="{theme.content_padding}">'
        f"<mj-column>{children}</mj-column>"
        "</mj-section>"
    )
