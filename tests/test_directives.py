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


def inline_contents(tokens: list[GenericToken]) -> list[str]:
    """Return every inline token's raw content in stream order."""
    return [token.content for token in tokens if token.type == "inline"]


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


class TestCard:
    """``card`` tokens wrap ordinary block Markdown with original positions."""

    def test_card_wraps_heading_list_and_fence_with_authored_lines(self) -> None:
        """A card body keeps every block token at its authored line."""
        source = (
            "::: card\n"
            "### Title\n"
            "\n"
            "- one\n"
            "- two\n"
            "\n"
            "```js\n"
            "x=1\n"
            "```\n"
            ":::\n"
        )

        tokens = parse(source)

        assert types(tokens) == ["card"]
        card = tokens[0]
        assert (card.nesting, card.tag, card.info, card.content) == (0, "", "", "")
        assert card.attrs == {}
        assert (card.line, card.column) == (1, 1)
        assert types(card.children) == [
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
        heading = card.children[0]
        assert heading.tag == "h3"
        assert (heading.line, heading.column) == (2, 1)
        assert card.children[1].content == "Title"
        assert (card.children[3].line, card.children[3].column) == (4, 1)
        assert card.children[4].line == 4
        fence = card.children[-1]
        assert (fence.info, fence.content) == ("js", "x=1\n")
        assert (fence.line, fence.column) == (7, 1)

    def test_card_body_parses_table_and_button_blocks(self) -> None:
        """A card body supports GFM tables and attribute links (buttons)."""
        source = (
            "::: card\n"
            "| A | B |\n"
            "|---|---|\n"
            "| 1 | 2 |\n"
            "\n"
            "[Go](https://example.com){.button}\n"
            ":::\n"
        )

        card = parse(source)[0]

        table = next(token for token in card.children if token.type == "table_open")
        assert (table.line, table.column) == (2, 1)

        inline_tokens = [token for token in card.children if token.type == "inline"]
        button_inline = next(
            token for token in inline_tokens if "example.com" in token.content
        )
        link = next(
            child for child in button_inline.children if child.type == "link_open"
        )
        assert link.attrs == {
            "href": "https://example.com",
            "class": "button",
        }
        assert (link.line, link.column) == (6, 1)

    def test_minimal_card_has_empty_attrs(self) -> None:
        """A minimal card is one atomic token with no authored attributes."""
        tokens = parse("::: card\nBody\n:::\n")

        assert types(tokens) == ["card"]
        card = tokens[0]
        assert card.attrs == {}
        assert types(card.children) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert card.children[1].content == "Body"
        assert card.children[0].line == 2


class TestCallout:
    """``callout`` tokens carry only the authored ``variant`` attribute."""

    def test_callout_without_variant_injects_no_default(self) -> None:
        """The parser leaves ``attrs`` empty; the builder defaults to ``info``."""
        tokens = parse("::: callout\nBody\n:::\n")

        assert types(tokens) == ["callout"]
        callout = tokens[0]
        assert (callout.nesting, callout.tag, callout.info, callout.content) == (
            0,
            "",
            "",
            "",
        )
        assert callout.attrs == {}
        assert (callout.line, callout.column) == (1, 1)
        assert types(callout.children) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert callout.children[1].content == "Body"
        assert callout.children[0].line == 2

    @pytest.mark.parametrize("variant", ["info", "success", "warning", "error"])
    def test_callout_authored_variant_reaches_attrs(self, variant: str) -> None:
        """Every authored variant is preserved verbatim, including ``info``."""
        tokens = parse(f"::: callout {variant}\nBody\n:::\n")

        assert types(tokens) == ["callout"]
        assert tokens[0].attrs == {"variant": variant}
        assert tokens[0].children[1].content == "Body"


class TestFenceSafety:
    """``:::` inside fenced code is code, never a directive."""

    def test_fenced_spacer_markers_stay_one_fence_token(self) -> None:
        """Both marker lines are preserved inside the fence content."""
        tokens = parse("```markdown\n::: spacer\n:::\n```\n")

        assert types(tokens) == ["fence"]
        assert tokens[0].content == "::: spacer\n:::\n"
        assert tokens[0].info == "markdown"
        assert "spacer" not in types(tokens)

    def test_card_body_fence_with_marker_is_one_fence_token(self) -> None:
        """A ``:::`` inside a card fence does not close the card."""
        tokens = parse("::: card\n```\n:::\n```\n:::\n")

        assert types(tokens) == ["card"]
        card = tokens[0]
        assert types(card.children) == ["fence"]
        assert card.children[0].content == ":::\n"
        assert (card.children[0].line, card.children[0].column) == (2, 1)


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
        tokens = parse("::: alert\nBody\n:::\n")

        assert types(tokens) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(tokens) == "::: alert\nBody\n:::"

    def test_unknown_callout_variant_keeps_its_lines_literal(self) -> None:
        """An unknown callout variant makes the whole block literal."""
        tokens = parse("::: callout danger\nBody\n:::\n")

        assert types(tokens) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(tokens) == "::: callout danger\nBody\n:::"

    def test_callout_key_value_arguments_keep_the_block_literal(self) -> None:
        """``callout`` accepts one positional variant, never ``key=value``."""
        tokens = parse("::: callout variant=warning\nBody\n:::\n")

        assert types(tokens) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(tokens) == "::: callout variant=warning\nBody\n:::"

    def test_card_argument_keeps_the_block_literal(self) -> None:
        """``card`` takes no argument; extra text makes it literal."""
        tokens = parse("::: card extra\nBody\n:::\n")

        assert types(tokens) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(tokens) == "::: card extra\nBody\n:::"

    def test_unclosed_card_keeps_its_lines_literal(self) -> None:
        """An unclosed card produces no directive token and loses nothing."""
        tokens = parse("::: card\nBody\n")

        assert types(tokens) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(tokens) == "::: card\nBody"

    def test_nested_container_keeps_the_whole_outer_block_literal(self) -> None:
        """A nested opener in a card makes the entire outer block literal."""
        tokens = parse("::: card\n::: callout\nBody\n:::\n:::\n")

        assert types(tokens) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(tokens) == "::: card\n::: callout\nBody\n:::\n:::"

    def test_callout_nested_columns_keeps_the_outer_block_literal(self) -> None:
        """A nested columns opener in a callout keeps the callout literal."""
        tokens = parse("::: callout\n::: columns\n:::\n:::\n")

        assert types(tokens) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(tokens) == "::: callout\n::: columns\n:::\n:::"
        assert "callout" not in types(tokens)
        assert "columns" not in types(tokens)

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


class TestKpis:
    """``kpis`` tokens carry the parsed list body with authored positions."""

    def test_kpis_emits_atomic_token_with_list_children(self) -> None:
        """A KPI body list becomes the token's block children at real lines."""
        source = "::: kpis\n- Revenue: $12,400\n- Customers: 1,240\n:::\n"

        tokens = parse(source)

        assert types(tokens) == ["kpis"]
        kpis = tokens[0]
        assert (kpis.nesting, kpis.tag, kpis.info, kpis.content) == (0, "", "", "")
        assert kpis.attrs == {}
        assert (kpis.line, kpis.column) == (1, 1)
        assert types(kpis.children) == [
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
        ]
        assert (kpis.children[0].line, kpis.children[0].column) == (2, 1)
        assert kpis.children[3].content == "Revenue: $12,400"
        assert (kpis.children[6].line, kpis.children[6].column) == (3, 1)
        assert kpis.children[8].content == "Customers: 1,240"


class TestSteps:
    """``steps`` tokens carry the parsed task list with checkbox attrs."""

    def test_steps_emits_atomic_token_with_task_list_children(self) -> None:
        """Task items keep their checked state in the ordinary list tokens."""
        source = "::: steps\n- [x] Done\n- [ ] Next\n:::\n"

        tokens = parse(source)

        assert types(tokens) == ["steps"]
        steps = tokens[0]
        assert (steps.nesting, steps.tag, steps.info, steps.content) == (0, "", "", "")
        assert steps.attrs == {}
        assert (steps.line, steps.column) == (1, 1)
        assert steps.children[0].type == "bullet_list_open"
        items = [child for child in steps.children if child.type == "list_item_open"]
        assert [item.attrs for item in items] == [
            {"class": "task-list-item", "checked": "true"},
            {"class": "task-list-item", "checked": "false"},
        ]
        assert (items[0].line, items[0].column) == (2, 1)
        assert (items[1].line, items[1].column) == (3, 1)


class TestRating:
    """``rating`` tokens carry only the authored value and no children."""

    def test_rating_emits_value_attr_and_no_children(self) -> None:
        """A valid rating is one leaf token at the opener line, column 1."""
        tokens = parse("::: rating 4\n:::\n")

        assert types(tokens) == ["rating"]
        rating = tokens[0]
        assert (rating.nesting, rating.tag, rating.info, rating.content) == (
            0,
            "",
            "",
            "",
        )
        assert rating.attrs == {"value": "4"}
        assert rating.children == []
        assert (rating.line, rating.column) == (1, 1)

    @pytest.mark.parametrize("value", [1, 2, 3, 4, 5])
    def test_rating_accepts_every_value_in_range(self, value: int) -> None:
        """The parser accepts each integer in ``1..5`` without defaulting."""
        tokens = parse(f"::: rating {value}\n:::\n")

        assert types(tokens) == ["rating"]
        assert tokens[0].attrs == {"value": str(value)}

    @pytest.mark.parametrize(
        "opener",
        [
            "::: rating 0",
            "::: rating 6",
            "::: rating",
            "::: rating four",
            "::: rating 4 5",
            "::: rating 4.0",
        ],
    )
    def test_rating_invalid_arguments_keep_the_block_literal(self, opener: str) -> None:
        """Missing, out-of-range, non-integer and extra args stay literal."""
        tokens = parse(f"{opener}\n:::\n")

        assert types(tokens) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(tokens) == f"{opener}\n:::"

    def test_rating_non_whitespace_body_keeps_the_block_literal(self) -> None:
        """A rating body must be whitespace only."""
        tokens = parse("::: rating 4\nBody\n:::\n")

        assert types(tokens) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(tokens) == "::: rating 4\nBody\n:::"

    def test_unclosed_rating_keeps_the_block_literal(self) -> None:
        """A rating without its closer produces no directive token."""
        tokens = parse("::: rating 4\n")

        assert types(tokens) == [
            "paragraph_open",
            "inline",
            "paragraph_close",
        ]
        assert inline_content(tokens) == "::: rating 4"


class TestDataFallback:
    """Invalid ``kpis``/``steps`` blocks stay literal, never promoted."""

    def test_kpis_argument_keeps_the_block_literal(self) -> None:
        """``kpis`` takes no argument; extra text makes the opener malformed."""
        tokens = parse("::: kpis color=red\n- Revenue: 1\n:::\n")

        assert "kpis" not in types(tokens)
        assert inline_contents(tokens) == [
            "::: kpis color=red",
            "Revenue: 1\n:::",
        ]

    def test_unclosed_kpis_keeps_the_block_literal(self) -> None:
        """An unclosed ``kpis`` produces no directive token and loses nothing."""
        tokens = parse("::: kpis\n- Revenue: 1\n")

        assert "kpis" not in types(tokens)
        assert inline_contents(tokens) == ["::: kpis", "Revenue: 1"]

    def test_kpis_nested_opener_keeps_the_whole_outer_block_literal(self) -> None:
        """A nested opener in ``kpis`` keeps every marker literal."""
        tokens = parse("::: kpis\n::: card\n- Revenue: 1\n:::\n:::\n")

        assert "kpis" not in types(tokens)
        assert "card" not in types(tokens)
        assert inline_contents(tokens) == [
            "::: kpis\n::: card",
            "Revenue: 1\n:::\n:::",
        ]

    def test_steps_nested_opener_keeps_the_whole_outer_block_literal(self) -> None:
        """A nested opener in ``steps`` keeps every marker literal."""
        tokens = parse("::: steps\n::: callout\n- [x] Done\n:::\n:::\n")

        assert "steps" not in types(tokens)
        assert "callout" not in types(tokens)
        assert inline_contents(tokens) == [
            "::: steps\n::: callout",
            "Done\n:::\n:::",
        ]


class TestDataPositionsAndFences:
    """Data directives keep authored lines and never scan inside fences."""

    def test_data_directives_keep_the_opener_and_body_lines(self) -> None:
        """Directive tokens point at the opener; body blocks keep real lines."""
        source = "# Intro\n\n::: rating 3\n:::\n\n::: kpis\n- Revenue: 1\n:::\n"

        tokens = parse(source)

        assert types(tokens) == [
            "heading_open",
            "inline",
            "heading_close",
            "rating",
            "kpis",
        ]
        assert (tokens[3].line, tokens[3].column) == (3, 1)
        assert (tokens[4].line, tokens[4].column) == (6, 1)
        assert tokens[4].children[0].line == 7

    def test_fenced_rating_markers_stay_one_fence_token(self) -> None:
        """Both rating marker lines are preserved inside the fence content."""
        tokens = parse("```markdown\n::: rating 4\n:::\n```\n")

        assert types(tokens) == ["fence"]
        assert tokens[0].content == "::: rating 4\n:::\n"
        assert tokens[0].info == "markdown"

    def test_kpis_body_fence_with_marker_does_not_close_the_block(self) -> None:
        """A ``:::`` inside a KPI body fence never closes the block."""
        tokens = parse("::: kpis\n```\n:::\n```\n- Revenue: 1\n:::\n")

        assert types(tokens) == ["kpis"]
        fence = next(child for child in tokens[0].children if child.type == "fence")
        assert fence.content == ":::\n"
        assert (fence.line, fence.column) == (2, 1)


class TestChartDirective:
    """``chart`` tokens carry the parsed body list with authored positions."""

    def test_chart_emits_atomic_token_with_plain_list_children(self) -> None:
        """A minimal chart is one atomic token whose body is a plain list."""
        source = "::: chart\n- Groceries: 420\n- Dining: 260\n:::\n"

        tokens = parse(source)

        assert types(tokens) == ["chart"]
        chart = tokens[0]
        assert (chart.nesting, chart.tag, chart.info, chart.content) == (
            0,
            "",
            "",
            "",
        )
        assert chart.attrs == {}
        assert (chart.line, chart.column) == (1, 1)
        assert types(chart.children) == [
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
        ]
        assert (chart.children[0].line, chart.children[0].column) == (2, 1)
        assert chart.children[3].content == "Groceries: 420"
        assert (chart.children[6].line, chart.children[6].column) == (3, 1)
        assert chart.children[8].content == "Dining: 260"

    def test_chart_accepts_an_ordered_list_body(self) -> None:
        """The contract allows an ordered list as a chart body."""
        chart = parse("::: chart\n1. A: 1\n2. B: 2\n:::\n")[0]

        assert chart.children[0].type == "ordered_list_open"
        assert chart.children[3].content == "A: 1"
        assert chart.children[8].content == "B: 2"

    def test_chart_leaves_item_validation_to_the_builder(self) -> None:
        """A structurally valid chart body reaches the builder unvalidated."""
        chart = parse("::: chart\n- Debt: -20\n:::\n")[0]

        assert chart.children[3].content == "Debt: -20"


class TestSparklineDirective:
    """``sparkline`` tokens carry the parsed body list with authored positions."""

    def test_sparkline_emits_atomic_token_with_plain_list_children(self) -> None:
        """A minimal sparkline is one atomic token whose body is a plain list."""
        tokens = parse("::: sparkline\n- 12\n- 18\n:::\n")

        assert types(tokens) == ["sparkline"]
        sparkline = tokens[0]
        assert (
            sparkline.nesting,
            sparkline.tag,
            sparkline.info,
            sparkline.content,
        ) == (
            0,
            "",
            "",
            "",
        )
        assert sparkline.attrs == {}
        assert (sparkline.line, sparkline.column) == (1, 1)
        assert sparkline.children[0].type == "bullet_list_open"
        assert (sparkline.children[0].line, sparkline.children[0].column) == (2, 1)
        assert sparkline.children[3].content == "12"
        assert (sparkline.children[6].line, sparkline.children[6].column) == (3, 1)
        assert sparkline.children[8].content == "18"

    def test_sparkline_leaves_item_validation_to_the_builder(self) -> None:
        """A structurally valid sparkline body reaches the builder unvalidated."""
        sparkline = parse("::: sparkline\n- high\n:::\n")[0]

        assert sparkline.children[3].content == "high"


class TestChartSparklineFallback:
    """Malformed or nested ``chart``/``sparkline`` blocks stay literal."""

    def test_chart_argument_keeps_the_block_literal(self) -> None:
        """``chart`` takes no argument; extra text makes the opener malformed."""
        tokens = parse("::: chart color=red\n- A: 1\n:::\n")

        assert "chart" not in types(tokens)
        assert inline_contents(tokens) == ["::: chart color=red", "A: 1\n:::"]

    def test_sparkline_argument_keeps_the_block_literal(self) -> None:
        """``sparkline`` takes no argument; extra text is malformed."""
        tokens = parse("::: sparkline height=40\n- 12\n:::\n")

        assert "sparkline" not in types(tokens)
        assert inline_contents(tokens) == [
            "::: sparkline height=40",
            "12\n:::",
        ]

    def test_unclosed_chart_keeps_the_block_literal(self) -> None:
        """A chart without its closer produces no directive token."""
        tokens = parse("::: chart\n- A: 1\n")

        assert "chart" not in types(tokens)
        assert inline_contents(tokens) == ["::: chart", "A: 1"]

    def test_unclosed_sparkline_keeps_the_block_literal(self) -> None:
        """A sparkline without its closer produces no directive token."""
        tokens = parse("::: sparkline\n- 12\n")

        assert "sparkline" not in types(tokens)
        assert inline_contents(tokens) == ["::: sparkline", "12"]

    def test_chart_nested_opener_keeps_the_whole_outer_block_literal(self) -> None:
        """A nested opener in a chart keeps every marker literal."""
        tokens = parse("::: chart\n::: card\n- A: 1\n:::\n:::\n")

        assert "chart" not in types(tokens)
        assert "card" not in types(tokens)
        assert inline_contents(tokens) == [
            "::: chart\n::: card",
            "A: 1\n:::\n:::",
        ]

    def test_sparkline_nested_opener_keeps_the_whole_outer_block_literal(self) -> None:
        """A nested opener in a sparkline keeps every marker literal."""
        tokens = parse("::: sparkline\n::: callout\n- 12\n:::\n:::\n")

        assert "sparkline" not in types(tokens)
        assert "callout" not in types(tokens)
        assert inline_contents(tokens) == [
            "::: sparkline\n::: callout",
            "12\n:::\n:::",
        ]

    def test_fenced_chart_markers_stay_one_fence_token(self) -> None:
        """A fenced ``::: chart``/``:::`` pair is one fence token."""
        tokens = parse("```markdown\n::: chart\n:::\n```\n")

        assert types(tokens) == ["fence"]
        assert tokens[0].content == "::: chart\n:::\n"
        assert tokens[0].info == "markdown"

    def test_fenced_sparkline_markers_stay_one_fence_token(self) -> None:
        """A fenced ``::: sparkline``/``:::`` pair is one fence token."""
        tokens = parse("```markdown\n::: sparkline\n:::\n```\n")

        assert types(tokens) == ["fence"]
        assert tokens[0].content == "::: sparkline\n:::\n"
        assert tokens[0].info == "markdown"

    def test_chart_body_fence_with_marker_does_not_close_the_block(self) -> None:
        """A ``:::`` inside a chart body fence never closes the block."""
        chart = parse("::: chart\n```\n:::\n```\n- A: 1\n:::\n")[0]

        fence = next(child for child in chart.children if child.type == "fence")
        assert fence.content == ":::\n"
        assert (fence.line, fence.column) == (2, 1)

    def test_four_colon_chart_closes_with_four_colons(self) -> None:
        """A ``::::`` opener accepts its same-length closer."""
        tokens = parse(":::: chart\n- A: 1\n::::\n")

        assert types(tokens) == ["chart"]
        assert (tokens[0].line, tokens[0].column) == (1, 1)
        assert tokens[0].children[3].content == "A: 1"

    def test_chart_and_sparkline_keep_the_opener_and_body_lines(self) -> None:
        """Directive tokens point at the opener; body blocks keep real lines."""
        source = "# Intro\n\n::: chart\n- A: 1\n:::\n\n::: sparkline\n- 12\n:::\n"

        tokens = parse(source)

        assert types(tokens) == [
            "heading_open",
            "inline",
            "heading_close",
            "chart",
            "sparkline",
        ]
        assert (tokens[3].line, tokens[3].column) == (3, 1)
        assert tokens[3].children[0].line == 4
        assert (tokens[4].line, tokens[4].column) == (7, 1)
        assert tokens[4].children[0].line == 8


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
