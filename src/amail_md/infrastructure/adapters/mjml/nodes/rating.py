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

"""Rating MJML node: renders Rating as accessible Unicode stars."""

from __future__ import annotations

from amail_md.core.models.email_structure.rating import Rating

from ..registry import register_node
from ..theme_context import current_theme

#: Number of stars in every rating.
_STAR_COUNT = 5
_FILLED_STAR = "★"
_EMPTY_STAR = "☆"


@register_node(Rating)
def render_rating(element: Rating) -> str:
    """
    Render a Rating to a themed ``<mj-text>`` line of Unicode stars.

    Filled stars (``★``) use ``accent_color`` and empty stars (``☆``) use
    ``muted_color``, both at 20px with letter spacing. The stars are wrapped in
    a ``role="img"`` span whose ``aria-label`` reads ``"N out of 5"``, and a
    visible caption in ``muted_color`` follows them. No image, SVG or icon
    font is used.

    Args:
        element: The Rating EmailStructure to render.

    Returns:
        An MJML ``<mj-text>`` string with the stars and caption.

    """
    theme = current_theme()
    filled = _FILLED_STAR * element.value
    empty = _EMPTY_STAR * (_STAR_COUNT - element.value)
    label = f"{element.value} out of {_STAR_COUNT}"
    return (
        f'<mj-text><span role="img" aria-label="{label}">'
        f'<span style="color:{theme.accent_color};font-size:20px;'
        f'letter-spacing:2px;">{filled}</span>'
        f'<span style="color:{theme.muted_color};font-size:20px;'
        f'letter-spacing:2px;">{empty}</span>'
        "</span> "
        f'<span style="color:{theme.muted_color};font-size:13px;">'
        f"{label}</span></mj-text>"
    )
