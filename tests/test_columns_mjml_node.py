"""
Tests for Columns MJML node.

These tests verify that Columns → MJML conversion works correctly.
They should FAIL until the renderer is implemented (test-first workflow).

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange → Act → Assert.
"""

import pytest

from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.button import Button
from amail_md.core.models.email_structure.column_cell import ColumnCell
from amail_md.core.models.email_structure.columns import Columns
from amail_md.core.models.email_structure.paragraph import Paragraph
from amail_md.core.models.email_structure.spacer import Spacer
from amail_md.infrastructure.adapters.mjml.nodes.columns import render_columns


class _UnknownElement(EmailStructure):
    """An EmailStructure subclass with no registered MJML renderer."""


class TestColumnsMjmlNode:
    """Tests for render_columns function."""

    def test_render_columns_returns_string(self) -> None:
        """render_columns must return a string."""
        c = Columns(columns=[ColumnCell(children=[])])
        result = render_columns(c)
        assert isinstance(result, str)

    def test_render_columns_contains_mj_section(self) -> None:
        """render_columns must produce <mj-section> element."""
        c = Columns(columns=[ColumnCell(children=[])])
        result = render_columns(c)
        assert result.startswith("<mj-section")
        assert result.endswith("</mj-section>")

    def test_render_columns_contains_mj_column(self) -> None:
        """render_columns must include <mj-column> elements."""
        c = Columns(columns=[ColumnCell(children=[]), ColumnCell(children=[])])
        result = render_columns(c)
        assert result.count("<mj-column") == 2

    def test_render_columns_with_gap(self) -> None:
        """render_columns must include padding for gap."""
        c = Columns(columns=[ColumnCell(children=[])], gap="24px")
        result = render_columns(c)
        assert "padding" in result


class TestColumnsMjmlChildRendering:
    """Cell children render through the shared MJML registry."""

    def test_render_columns_renders_real_child_nodes(self) -> None:
        """Paragraph, Button and Spacer become their real MJML nodes."""
        cell = ColumnCell(
            children=[
                Paragraph(text="Hello"),
                Button(href="https://example.com", text="Go"),
                Spacer(height="8px"),
            ]
        )

        result = render_columns(Columns(columns=[cell]))

        assert "<mj-text><p>Hello</p></mj-text>" in result
        assert "<mj-button " in result
        assert ">Go</mj-button>" in result
        assert '<mj-spacer height="8px" />' in result
        assert "Paragraph(text=" not in result
        assert "Button(" not in result

    def test_render_columns_applies_cell_width(self) -> None:
        """An authored column width becomes the ``mj-column`` width attribute."""
        cell = ColumnCell(width="50%", children=[])

        result = render_columns(Columns(columns=[cell], gap=""))

        assert '<mj-column width="50%">' in result

    def test_render_columns_halves_gap_into_horizontal_padding(self) -> None:
        """A ``24px`` gap maps to ``12px`` of horizontal padding per side."""
        result = render_columns(Columns(columns=[ColumnCell(children=[])], gap="24px"))

        assert '<mj-column padding="0 12px">' in result

    def test_render_columns_default_gap_pads_each_side_by_half(self) -> None:
        """The default ``16px`` gap pads each side by ``8px``."""
        result = render_columns(Columns(columns=[ColumnCell(children=[])]))
        assert '<mj-column padding="0 8px">' in result

    def test_render_columns_raises_for_unregistered_child(self) -> None:
        """An unregistered child type is a hard rendering error."""
        cell = ColumnCell(children=[_UnknownElement()])

        with pytest.raises(NotImplementedError):
            render_columns(Columns(columns=[cell]))


class TestColumnsMjmlNodeRegistry:
    """Tests that render_columns is registered in RENDER_REGISTRY."""

    def test_columns_node_is_registered(self) -> None:
        """Columns must be registered in RENDER_REGISTRY."""
        from amail_md.core.models.email_structure.columns import Columns
        from amail_md.infrastructure.adapters.mjml.registry import RENDER_REGISTRY

        assert Columns in RENDER_REGISTRY

    def test_registered_node_is_render_columns(self) -> None:
        """Registered Columns renderer must be render_columns."""
        from amail_md.core.models.email_structure.columns import Columns
        from amail_md.infrastructure.adapters.mjml.nodes.columns import render_columns
        from amail_md.infrastructure.adapters.mjml.registry import RENDER_REGISTRY

        assert RENDER_REGISTRY[Columns] is render_columns
