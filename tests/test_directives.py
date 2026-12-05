"""
Executable matrix for the ``:::` directive containers (ADR-014, ACT-03).

These tests pin the token contract produced by the comrak parser, the only
parser after ADR-015. Every case is a real parse: no mocks and no hand-built
tokens, so a broken scanner or a wrong position fails the suite.

Test naming: ``test_<unit>_<behavior>_<condition>``.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

import pytest

from amail_md import markdown_to_email
from amail_md.core.ports.generic_token import GenericToken
from amail_md.infrastructure.adapters.parser import get_parser


def parse(source: str) -> list[GenericToken]:
    """Parse Markdown through the real comrak parser."""
    return get_parser().parse(source)


def types(tokens: list[GenericToken]) -> list[str]:
    """Return the token types in stream order."""
    return [token.type for token in tokens]


def inline_content(tokens: list[GenericToken]) -> str:
    """Return the inline token's raw content from a paragraph token triple."""
    return tokens[1].content


class TestSpacer:
    """``:::` spacer tokens are atomic and keep only authored attrs."""

    def test_spacer_emits_one_atomic_token_at_the_opener_line(self) -> None:
        """A minimal spacer is one self-closing token at line 1, column 1."""
        tokens = parse("::: spacer\n:::\n")

        assert types(tokens) == ["spacer"]
        spacer = tokens[0]
        assert (spacer.nesting, spacer.tag, spacer.info, spacer.content) == (
            0,
            "",
            "",
            "",
        )
        assert spacer.attrs == {}
        assert spacer.children == []
        assert (spacer.line, spacer.column) == (1, 1)

    @pytest.mark.parametrize(
        ("opener", "expected"),
        [
            ('::: spacer height="32px"', "32px"),
            ("::: spacer height='32px'", "32px"),
            ("::: spacer height=32px", "32px"),
        ],
    )
    def test_spacer_height_accepts_quoted_and_bare_values(
        self, opener: str, expected: str
    ) -> None:
        """Quoted and bare attribute values reach ``attrs['height']``."""
        tokens = parse(f"{opener}\n:::\n")

        assert tokens[0].attrs == {"height": expected}

    def test_spacer_ignores_unknown_attrs_and_injects_no_defaults(self) -> None:
        """Only recognized keys are kept; the parser never adds defaults."""
        tokens = parse('::: spacer color="red"\n:::\n')

        assert tokens[0].attrs == {}


class TestColumns:
    """``columns``/``column`` nesting, attrs and cell bodies."""

    def test_columns_wrap_two_cells_with_original_block_positions(self) -> None:
        """Two cells become ``column`` children with paragraph blocks inside."""
        source = "::: columns\n::: column\nLeft\n:::\n::: column\nRight\n:::\n:::\n"

        tokens = parse(source)

        assert types(tokens) == ["columns"]
        columns = tokens[0]
        assert (columns.nesting, columns.tag, columns.content) == (0, "", "")
        assert columns.attrs == {}
        assert (columns.line, columns.column) == (1, 1)
        assert types(columns.children) == ["column", "column"]

        first, second = columns.children
        assert (first.nesting, first.tag, first.content) == (0, "", "")
        assert (first.line, first.column) == (2, 1)
        assert types(first.children) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(first.children) == "Left"
        assert (first.children[0].line, first.children[0].column) == (3, 1)
        assert first.children[1].line == 3
        assert first.children[1].children[0].content == "Left"

        assert (second.line, second.column) == (5, 1)
        assert inline_content(second.children) == "Right"
        assert second.children[0].line == 6

    def test_columns_and_column_keep_width_and_gap_attrs(self) -> None:
        """Authored ``gap``/``width`` reach the matching tokens only."""
        source = (
            '::: columns gap="24px"\n'
            '::: column width="50%"\n'
            "Left\n"
            ":::\n"
            '::: column width="50%"\n'
            "Right\n"
            ":::\n"
            ":::\n"
        )

        columns = parse(source)[0]

        assert columns.attrs == {"gap": "24px"}
        assert [column.attrs for column in columns.children] == [
            {"width": "50%"},
            {"width": "50%"},
        ]

    def test_columns_ignores_unknown_keys_on_container_and_cells(self) -> None:
        """Unknown keys never reach ``attrs`` and no defaults appear."""
        source = (
            '::: columns gap="8px" ignored="x"\n'
            '::: column width="40%" data-kind="hero"\n'
            "Cell\n"
            ":::\n"
            ":::\n"
        )

        columns = parse(source)[0]

        assert columns.attrs == {"gap": "8px"}
        assert columns.children[0].attrs == {"width": "40%"}

    def test_column_children_include_heading_list_and_fence_with_lines(self) -> None:
        """A cell body keeps every block token at its authored line."""
        source = (
            "::: columns\n"
            "::: column\n"
            "### Title\n"
            "\n"
            "- one\n"
            "- two\n"
            "\n"
            "```js\n"
            "x=1\n"
            "```\n"
            ":::\n"
            ":::\n"
        )

        column = parse(source)[0].children[0]

        assert types(column.children) == [
            "heading_open",
            "inline",
            "heading_close",
            "bullet_list_open",
            "list_item_open",
            "paragraph_open",
            "inline",
            "paragraph_close",
            "list_item_close",
            "list_item_open",
            "paragraph_open",
            "inline",
            "paragraph_close",
            "list_item_close",
            "bullet_list_close",
            "fence",
        ]
        heading = column.children[0]
        assert heading.tag == "h3"
        assert (heading.line, heading.column) == (3, 1)
        assert column.children[1].content == "Title"
        assert (column.children[3].line, column.children[3].column) == (5, 1)
        assert column.children[4].line == 5
        fence = column.children[-1]
        assert (fence.info, fence.content) == ("js", "x=1\n")
        assert (fence.line, fence.column) == (8, 1)

    def test_directive_positions_do_not_shift_preceding_blocks(self) -> None:
        """A document keeps authored positions on both plain and nested tokens."""
        source = (
            "# Intro\n"
            "\n"
            "Paragraph.\n"
            "\n"
            "::: columns\n"
            "::: column\n"
            "Cell\n"
            ":::\n"
            ":::\n"
        )

        tokens = parse(source)

        assert types(tokens) == [
            "heading_open",
            "inline",
            "heading_close",
            "paragraph_open",
            "inline",
            "paragraph_close",
            "columns",
        ]
        assert (tokens[0].line, tokens[0].column) == (1, 1)
        assert (tokens[3].line, tokens[3].column) == (3, 1)
        columns = tokens[6]
        assert (columns.line, columns.column) == (5, 1)
        column = columns.children[0]
        assert (column.line, column.column) == (6, 1)
        assert (column.children[0].line, column.children[0].column) == (7, 1)
        assert column.children[1].line == 7

    def test_fence_inside_a_cell_is_not_scanned_for_a_closer(self) -> None:
        """A ``:::`` inside a fenced cell body stays a fence, not a closer."""
        source = "::: columns\n::: column\n```\n:::\n```\n:::\n:::\n"

        columns = parse(source)[0]

        assert types(columns.children) == ["column"]
        column = columns.children[0]
        assert types(column.children) == ["fence"]
        assert column.children[0].content == ":::\n"


class TestFenceSafety:
    """``:::` inside fenced code is code, never a directive."""

    def test_fenced_spacer_markers_stay_one_fence_token(self) -> None:
        """Both marker lines are preserved inside the fence content."""
        tokens = parse("```markdown\n::: spacer\n:::\n```\n")

        assert types(tokens) == ["fence"]
        assert tokens[0].content == "::: spacer\n:::\n"
        assert tokens[0].info == "markdown"
        assert "spacer" not in types(tokens)


class TestLiteralFallback:
    """Malformed, unknown and stray markers stay literal Markdown."""

    def test_unclosed_columns_keeps_every_line_in_a_paragraph(self) -> None:
        """An unclosed ``columns`` produces paragraph tokens, losing nothing."""
        tokens = parse("::: columns\n::: column\nLeft\n")

        assert types(tokens) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(tokens) == "::: columns\n::: column\nLeft"
        assert (tokens[0].line, tokens[0].column) == (1, 1)

    def test_unknown_container_keeps_its_lines_literal(self) -> None:
        """An unknown directive name never produces a directive token."""
        tokens = parse("::: callout\nBody\n:::\n")

        assert types(tokens) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(tokens) == "::: callout\nBody\n:::"

    def test_top_level_column_keeps_its_lines_literal(self) -> None:
        """A ``column`` outside ``columns`` is not a directive."""
        tokens = parse("::: column\nLeft\n:::\n")

        assert types(tokens) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(tokens) == "::: column\nLeft\n:::"

    def test_spacer_non_whitespace_body_keeps_its_lines_literal(self) -> None:
        """A spacer body must be whitespace; anything else is literal."""
        tokens = parse("::: spacer\nLeft\n:::\n")

        assert types(tokens) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(tokens) == "::: spacer\nLeft\n:::"

    def test_malformed_columns_keeps_interior_markers_literal(self) -> None:
        """A malformed ``columns`` block never re-scans its interior markers."""
        tokens = parse("::: columns\n::: spacer\n:::\n:::\n")

        assert types(tokens) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(tokens) == "::: columns\n::: spacer\n:::\n:::"

    def test_spacer_requires_a_same_length_closer(self) -> None:
        """A ``::::`` opener is not closed by a ``:::`` line."""
        tokens = parse(":::: spacer\n:::\n")

        assert types(tokens) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(tokens) == ":::: spacer\n:::"

    def test_four_colon_spacer_closes_with_four_colons(self) -> None:
        """A ``::::`` opener accepts its same-length closer."""
        tokens = parse(":::: spacer height=32px\n::::\n")

        assert types(tokens) == ["spacer"]
        assert tokens[0].attrs == {"height": "32px"}
        assert (tokens[0].line, tokens[0].column) == (1, 1)


class TestDirectiveRenderingEndToEnd:
    """``:::` containers reach the compiled HTML as real content."""

    def test_columns_and_spacer_render_real_content_without_markers(self) -> None:
        """Two cells render their text inside columns; no literal marker leaks."""
        source = (
            '::: columns gap="24px"\n'
            '::: column width="50%"\n'
            "Left cell\n"
            ":::\n"
            '::: column width="50%"\n'
            "Right cell\n"
            ":::\n"
            ":::\n"
            "\n"
            '::: spacer height="16px"\n'
            ":::\n"
        )

        result = markdown_to_email(source)
        html = result["html"]

        assert "<p" in html
        assert "Left cell" in html
        assert "Right cell" in html
        assert html.count("Left cell") == 1
        assert html.count("Right cell") == 1
        assert ":::" not in html
        assert "Paragraph(text=" not in html
        assert result["warnings"] == []
