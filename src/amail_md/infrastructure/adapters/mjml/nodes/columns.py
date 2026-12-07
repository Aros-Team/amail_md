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

"""Columns MJML node: renders Columns EmailStructure to ``<mj-section>``."""

from __future__ import annotations

import re

from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.column_cell import ColumnCell
from amail_md.core.models.email_structure.columns import Columns

from ..registry import RENDER_REGISTRY, register_node

# A gap is a CSS length: a number followed by an optional unit or percent.
_GAP_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*([a-zA-Z%]*)\s*$")


@register_node(Columns)
def render_columns(element: Columns) -> str:
    """
    Render a Columns to an MJML ``<mj-section>`` element.

    Each :class:`~amail_md.core.models.email_structure.column_cell.ColumnCell`
    becomes one ``<mj-column>``. The authored cell ``width`` is passed through
    unchanged.

    The section carries ``padding="0"`` because the content card wrapper owns
    the outer padding; only the gap contributes horizontal column padding.

    The ``gap`` is approximated as horizontal inner padding split evenly
    between the two sides: a ``24px`` gap becomes ``padding="0 12px"`` (top and
    bottom zero, half the gap on the left and right). A gap that is not a
    number-plus-unit length falls back to the raw value on both sides. An empty
    gap adds no padding.

    Cell children are rendered through the shared MJML registry, so a cell's
    Paragraph, Button, Spacer, Code and other elements keep their real nodes;
    they are never stringified into ``<mj-text>``.

    Args:
        element: The Columns EmailStructure to render.

    Returns:
        An MJML string ``<mj-section><mj-column>...</mj-column></mj-section>``.

    Raises:
        NotImplementedError: If a cell child type has no registered renderer.

    """
    padding = _horizontal_padding(element.gap)
    cols_html = "".join(_render_column(cell, padding) for cell in element.columns)
    return f'<mj-section padding="0">{cols_html}</mj-section>'


def _render_column(cell: ColumnCell, padding: str) -> str:
    """
    Render one cell as an ``<mj-column>`` with width and gap padding.

    Args:
        cell: The ColumnCell to render.
        padding: The value for the column ``padding`` attribute, or ``""``.

    Returns:
        The ``<mj-column>`` markup with the cell's rendered children.

    Raises:
        NotImplementedError: If a cell child type has no registered renderer.

    """
    attrs = ""
    if cell.width:
        attrs += f' width="{cell.width}"'
    if padding:
        attrs += f' padding="{padding}"'
    return f"<mj-column{attrs}>{_render_cell(cell)}</mj-column>"


def _render_cell(cell: ColumnCell) -> str:
    """
    Render a ColumnCell's children through the shared MJML registry.

    Args:
        cell: The ColumnCell whose children are rendered.

    Returns:
        Concatenated MJML fragments for every child, in source order.

    Raises:
        NotImplementedError: If a child type has no registered renderer.

    """
    return "".join(_render_child(child) for child in cell.children)


def _render_child(child: EmailStructure) -> str:
    """
    Render one cell child through the shared MJML registry.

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


def _horizontal_padding(gap: str) -> str:
    """
    Convert a column gap into a deterministic horizontal padding value.

    Args:
        gap: The authored gap, such as ``"24px"``; may be empty.

    Returns:
        A CSS padding shorthand value with half the gap per side (for example
        ``"0 12px"``), ``""`` when the gap is empty, or the raw gap on both
        sides when it is not a number-plus-unit length.

    """
    if not gap or not gap.strip():
        return ""
    match = _GAP_RE.match(gap)
    if match is None:
        return f"0 {gap}"
    half = float(match.group(1)) / 2
    return f"0 {half:g}{match.group(2)}"
