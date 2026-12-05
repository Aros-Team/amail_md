"""
Tests for Columns builder.

These tests verify that GenericToken → Columns conversion works correctly.
They should FAIL until the builder is implemented (test-first workflow).

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange → Act → Assert.
"""

from amail_md.core.models.email_structure.heading import Heading
from amail_md.core.models.email_structure.list import List
from amail_md.core.models.email_structure.paragraph import Paragraph
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.segmenter.builders.columns import build_columns
from amail_md.infrastructure.adapters.parser import get_parser


def _parse_columns(source: str) -> GenericToken:
    """Parse ``source`` and return its single ``columns`` directive token."""
    return get_parser().parse(source)[0]


class TestColumnsBuilder:
    """Tests for build_columns function."""

    def test_build_columns_returns_columns_instance(self) -> None:
        """build_columns must return a Columns instance."""
        from amail_md.email_structure import Columns

        token = GenericToken(type="columns")
        token.children = [
            GenericToken(type="column"),
            GenericToken(type="column"),
        ]
        result = build_columns(token)
        assert isinstance(result, Columns)

    def test_build_columns_extracts_columns(self) -> None:
        """build_columns must extract columns from children tokens."""
        token = GenericToken(type="columns")
        token.children = [
            GenericToken(type="column"),
            GenericToken(type="column"),
        ]
        result = build_columns(token)
        assert len(result.columns) == 2

    def test_build_columns_gap_defaults_to_16px(self) -> None:
        """build_columns must default gap to '16px'."""
        token = GenericToken(type="columns")
        token.children = []
        result = build_columns(token)
        assert result.gap == "16px"

    def test_build_columns_extracts_gap(self) -> None:
        """build_columns must extract gap from attrs."""
        token = GenericToken(type="columns", attrs={"gap": "24px"})
        token.children = []
        result = build_columns(token)
        assert result.gap == "24px"

    def test_build_columns_empty(self) -> None:
        """build_columns must handle empty columns list."""
        token = GenericToken(type="columns")
        token.children = []
        result = build_columns(token)
        assert result.columns == []


class TestColumnsBuilderCellContent:
    """Cell children are segmented recursively into EmailStructure objects."""

    def test_build_columns_segments_paragraph_children_with_text_and_line(
        self,
    ) -> None:
        """Each cell body becomes typed elements at their authored lines."""
        token = _parse_columns(
            "::: columns\n"
            "::: column\n"
            "Left\n"
            ":::\n"
            "::: column\n"
            "Right\n"
            ":::\n"
            ":::\n"
        )

        result = build_columns(token)

        first, second = result.columns
        assert len(first.children) == 1
        assert isinstance(first.children[0], Paragraph)
        assert first.children[0].text == "Left"
        assert first.children[0].line == 3
        assert second.children[0].text == "Right"
        assert second.children[0].line == 6

    def test_build_columns_preserves_cell_width_and_gap(self) -> None:
        """Authored width and gap reach the cell and Columns model."""
        token = _parse_columns(
            '::: columns gap="24px"\n'
            '::: column width="50%"\n'
            "Left\n"
            ":::\n"
            '::: column width="50%"\n'
            "Right\n"
            ":::\n"
            ":::\n"
        )

        result = build_columns(token)

        assert result.gap == "24px"
        assert [cell.width for cell in result.columns] == ["50%", "50%"]

    def test_build_columns_empty_cell_has_empty_children(self) -> None:
        """A cell without a body yields an empty children list."""
        token = _parse_columns("::: columns\n::: column\n:::\n:::\n")

        result = build_columns(token)

        assert result.columns[0].children == []

    def test_build_columns_segments_heading_and_list_children(self) -> None:
        """A cell body keeps its heading and list as typed elements."""
        token = _parse_columns(
            "::: columns\n"
            "::: column\n"
            "### Title\n"
            "\n"
            "- one\n"
            "- two\n"
            ":::\n"
            ":::\n"
        )

        cell = build_columns(token).columns[0]

        assert isinstance(cell.children[0], Heading)
        assert cell.children[0].text == "Title"
        assert cell.children[0].line == 3
        assert isinstance(cell.children[1], List)
        assert cell.children[1].items == ["one", "two"]
        assert cell.children[1].line == 5


class TestColumnsBuilderRegistry:
    """Tests that build_columns is registered in BUILDER_REGISTRY."""

    def test_columns_builder_is_registered(self) -> None:
        """Columns builder must be registered in BUILDER_REGISTRY."""
        from amail_md.core.services.segmenter.registry import BUILDER_REGISTRY

        assert "columns" in BUILDER_REGISTRY

    def test_registered_builder_is_build_columns(self) -> None:
        """Registered columns builder must be build_columns."""
        from amail_md.core.services.segmenter.builders.columns import build_columns
        from amail_md.core.services.segmenter.registry import BUILDER_REGISTRY

        assert BUILDER_REGISTRY["columns"] is build_columns
