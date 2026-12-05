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

"""
MrmlCompiler adapter: compiles MJML to email-safe HTML.

Uses the mrml Rust library for fast, email-safe HTML compilation.
"""

from __future__ import annotations

from dataclasses import replace

import mrml

from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.columns import Columns
from amail_md.core.models.email_structure.image import Image
from amail_md.core.models.theme import Theme

from . import nodes  # noqa: F401 — forces decorator execution
from .registry import RENDER_REGISTRY


def resolve_resources(
    elements: list[EmailStructure], theme: Theme
) -> list[EmailStructure]:
    """
    Resolve resource paths on a copy of the element list.

    Images are copied with ``src`` resolved through
    :meth:`~amail_md.core.models.theme.Theme.resolve_resource`, so relative
    paths become absolute when ``resources-origin`` is configured. Absolute
    URLs are returned unchanged and the input list is never mutated.

    Args:
        elements: EmailStructure objects to render.
        theme: Resolved theme carrying the optional resource origin.

    Returns:
        A new list where image ``src`` values are resolved.

    """
    resolved: list[EmailStructure] = []
    for element in elements:
        if isinstance(element, Image):
            resolved.append(replace(element, src=theme.resolve_resource(element.src)))
        else:
            resolved.append(element)
    return resolved


def build_mjml(elements: list[EmailStructure], theme: Theme | None = None) -> str:
    """
    Assemble the themed MJML document from EmailStructure objects.

    Applies theme defaults to the head and body, wraps loose elements in a
    section/column so ``content_width`` takes effect, keeps section-level
    elements at the top level, and resolves relative resources.

    Args:
        elements: List of EmailStructure objects to render.
        theme: Resolved theme; ``None`` uses the documented defaults.

    Returns:
        MJML document string.

    Raises:
        NotImplementedError: If no renderer is registered for an element type.

    """
    active_theme = theme if theme is not None else Theme()
    mjml_lines = [
        "<mjml>",
        *_head_markup(active_theme),
        (
            f'<mj-body background-color="{active_theme.background_color}" '
            f'width="{active_theme.content_width}">'
        ),
        *_body_markup(elements, active_theme),
        "</mj-body>",
        "</mjml>",
    ]
    return "\n".join(mjml_lines)


def compile_mjml(elements: list[EmailStructure], theme: Theme | None = None) -> str:
    """
    Compile EmailStructure list to email-safe HTML.

    Renders each element to MJML via the registry, applies the theme defaults
    to the MJML head/body, resolves relative resources, and compiles to HTML
    via mrml.

    Args:
        elements: List of EmailStructure objects to render.
        theme: Resolved theme; ``None`` uses the documented defaults.

    Returns:
        Email-safe HTML string.

    Raises:
        NotImplementedError: If no renderer is registered for an element type.

    """
    output = mrml.to_html(build_mjml(elements, theme))
    return output.content


def _body_markup(elements: list[EmailStructure], theme: Theme) -> list[str]:
    """
    Render elements into MJML body content.

    Loose elements are grouped into one section/column so body width applies.
    Section-level elements such as ``Columns`` are emitted at the top level
    between groups.

    Args:
        elements: List of EmailStructure objects to render.
        theme: Resolved theme used to resolve relative resources.

    Returns:
        MJML body lines.

    """
    lines: list[str] = []
    group: list[str] = []

    for element in resolve_resources(elements, theme):
        if isinstance(element, Columns):
            lines.extend(_column_group(group))
            group = []
            lines.append(_render_element(element))
        else:
            group.append(_render_element(element))

    lines.extend(_column_group(group))
    return lines


def _column_group(rendered: list[str]) -> list[str]:
    """
    Wrap grouped element markup in a section and column.

    Args:
        rendered: Rendered MJML fragments for loose elements.

    Returns:
        MJML lines, or an empty list when the group is empty.

    """
    if not rendered:
        return []
    return [
        "<mj-section>",
        "<mj-column>",
        *rendered,
        "</mj-column>",
        "</mj-section>",
    ]


def _render_element(element: EmailStructure) -> str:
    """
    Render one element through the MJML registry.

    Args:
        element: The EmailStructure object to render.

    Returns:
        The element's MJML fragment.

    Raises:
        NotImplementedError: If no renderer is registered for the element type.

    """
    model_type = type(element)
    if model_type not in RENDER_REGISTRY:
        raise NotImplementedError(
            f"No MJML renderer registered for {model_type.__name__}"
        )
    return RENDER_REGISTRY[model_type](element)


def _head_markup(theme: Theme) -> list[str]:
    """
    Build the themed MJML head block.

    Args:
        theme: Resolved theme values.

    Returns:
        MJML head lines carrying global attributes and heading styles.

    """
    styles = ["<mj-style>"]
    if theme.headings_bold:
        styles.append("h1, h2, h3, h4, h5, h6 { font-weight: bold; }")

    heading_fonts = [
        theme.h1_font_family,
        theme.h2_font_family,
        theme.h3_font_family,
        theme.h4_font_family,
        theme.h5_font_family,
        theme.h6_font_family,
    ]
    for level, font_family in enumerate(heading_fonts, start=1):
        styles.append(f"h{level} {{ font-family: {font_family}; }}")
    styles.append("</mj-style>")

    return [
        "<mj-head>",
        "<mj-attributes>",
        f'<mj-all font-family="{theme.font_family}" color="{theme.text_color}" />',
        (
            f'<mj-button background-color="{theme.accent_color}" '
            f'border-radius="{theme.border_radius}" />'
        ),
        f'<mj-image border-radius="{theme.border_radius}" />',
        "</mj-attributes>",
        *styles,
        "</mj-head>",
    ]
