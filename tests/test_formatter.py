"""
Tests for the public ``format_markdown`` static formatter.

These tests pin the house Markdown style described in
``docs/planning/contracts.md`` (section ``format_markdown``). They are written
before the implementation exists, so importing ``format_markdown`` fails with
``ImportError`` until the implementation activity lands (TDD RED).

Rule groups covered:

- T-01 intent: ``format_markdown(source: str) -> str`` is pure and canonical.
- Block spacing: one blank line between blocks, no leading blanks, exactly one
  trailing newline.
- ATX headings: one space after the hashes, no closing hashes.
- Lists: ``-`` bullets, two-space nesting, sequential ordered numbering from
  the first number given.
- Inline: ``**bold**``, ``_italic_``, ``[text](url)``, minimal code backticks.
- Attributes: ``{.button}`` stays on the element line, space-separated.
- Tables: padded cells, ``>= 3`` dash separators, preserved alignment.
- Frontmatter and fenced code: preserved byte-for-byte.
- Prose: never hard-wrapped.
- Guarantees: idempotency and semantic equivalence of the segmented structure.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

from amail_md.core.services.segmenter.engine import segment
from amail_md.infrastructure.adapters.markdown_parser import MarkdownItParser


def _format(source: str) -> str:
    """
    Call the public formatter through its documented import path.

    Args:
        source: Markdown source to format.

    Returns:
        The canonical Markdown emitted by ``amail_md.format_markdown``.

    """
    from amail_md import format_markdown

    return format_markdown(source)


def _segment(source: str) -> list[object]:
    """
    Parse markdown and run the segmenter pipeline.

    Args:
        source: Markdown source to segment.

    Returns:
        The typed email-structure elements produced from the source.

    """
    return list(segment(MarkdownItParser().parse(source)))


class TestBlockSpacing:
    """Block elements are separated by exactly one blank line."""

    def test_format_collapses_repeated_blank_lines_between_blocks(self) -> None:
        """Several newlines between two blocks become a single blank line."""
        source = "# Title\n\n\n\nParagraph text\n"

        assert _format(source) == "# Title\n\nParagraph text\n"

    def test_format_removes_leading_blank_lines(self) -> None:
        """A formatted document never starts with blank lines."""
        source = "\n\n\n# Title\n"

        assert _format(source) == "# Title\n"

    def test_format_ends_with_exactly_one_trailing_newline(self) -> None:
        """Trailing blank lines collapse to a single final newline."""
        source = "# Title\n\n\n"

        assert _format(source) == "# Title\n"

    def test_format_adds_missing_trailing_newline(self) -> None:
        """A document without a final newline gains exactly one."""
        source = "# Title"

        assert _format(source) == "# Title\n"


class TestHeadings:
    """ATX headings use one space after the hashes and no closing hashes."""

    def test_format_normalizes_heading_spacing(self) -> None:
        """Extra spaces after the ATX marker collapse to a single space."""
        source = "##   Title\n"

        assert _format(source) == "## Title\n"

    def test_format_strips_closing_hashes(self) -> None:
        """Trailing closing hashes are removed from the heading line."""
        source = "## Title ##\n"

        assert _format(source) == "## Title\n"

    def test_format_preserves_heading_levels(self) -> None:
        """A six-hash heading keeps its level and text."""
        source = "###### Deep\n"

        assert _format(source) == "###### Deep\n"


class TestLists:
    """Lists use dash bullets, two-space nesting, and sequential numbering."""

    def test_format_uses_dash_bullets(self) -> None:
        """Asterisk bullets are rewritten as dash bullets."""
        source = "* one\n* two\n"

        assert _format(source) == "- one\n- two\n"

    def test_format_indents_nested_lists_with_two_spaces(self) -> None:
        """A four-space nested list is re-indented to two spaces."""
        source = "- one\n    - nested\n"

        assert _format(source) == "- one\n  - nested\n"

    def test_format_renumbers_ordered_lists_sequentially(self) -> None:
        """Repeated ``1.`` markers are renumbered from one."""
        source = "1. first\n1. second\n1. third\n"

        assert _format(source) == "1. first\n2. second\n3. third\n"

    def test_format_keeps_first_ordered_number_as_start(self) -> None:
        """Numbering starts from the first marker given, not from one."""
        source = "3. third\n7. fourth\n"

        assert _format(source) == "3. third\n4. fourth\n"


class TestInline:
    """Inline markers use the canonical spellings."""

    def test_format_uses_double_asterisks_for_bold(self) -> None:
        """Double-underscore strong emphasis becomes ``**bold**``."""
        source = "__bold__\n"

        assert _format(source) == "**bold**\n"

    def test_format_uses_underscores_for_italic(self) -> None:
        """Asterisk emphasis becomes ``_italic_``."""
        source = "*italic*\n"

        assert _format(source) == "_italic_\n"

    def test_format_removes_spaces_inside_link_markers(self) -> None:
        """Whitespace inside ``]( )`` around the URL is removed."""
        source = "[text]( https://example.com )\n"

        assert _format(source) == "[text](https://example.com)\n"

    def test_format_uses_minimal_backticks_for_inline_code(self) -> None:
        """A redundant double-backtick run collapses to a single backtick."""
        source = "``value``\n"

        assert _format(source) == "`value`\n"


class TestAttributes:
    """Attribute lists stay on the element line and are space-separated."""

    def test_format_keeps_attributes_on_element_line(self) -> None:
        """An inline attribute list stays attached to its element."""
        source = "[Go](https://example.com){.button}\n"

        assert _format(source) == "[Go](https://example.com){.button}\n"

    def test_format_space_separates_multiple_attributes(self) -> None:
        """Multiple attributes are separated by single spaces."""
        source = "[Go](https://example.com){.button   color=red}\n"

        assert _format(source) == "[Go](https://example.com){.button color=red}\n"


class TestTables:
    """Table cells are padded and the separator keeps alignment."""

    def test_format_pads_table_cells_to_column_width(self) -> None:
        """Header and data cells are padded to the widest cell per column."""
        source = "| Name | Age |\n| --- | --- |\n| Ada | 36 |\n"

        expected = "| Name | Age |\n| ---- | --- |\n| Ada  | 36  |\n"

        assert _format(source) == expected

    def test_format_preserves_table_column_alignment(self) -> None:
        """Left, center, and right alignment markers survive formatting."""
        source = (
            "| Left | Center | Right |\n" "| :--- | :---: | ---: |\n" "| a | b | c |\n"
        )

        expected = (
            "| Left | Center | Right |\n"
            "| :--- | :----: | ----: |\n"
            "| a    | b      | c     |\n"
        )

        assert _format(source) == expected


class TestFrontmatter:
    """A leading YAML frontmatter block is preserved byte-for-byte."""

    def test_format_preserves_frontmatter_byte_for_byte(self) -> None:
        """Internal frontmatter formatting and delimiters are untouched."""
        source = (
            "---\n"
            "title:   Spaced\n"
            "colors:\n"
            "  - red\n"
            "  - blue\n"
            "---\n"
            "\n"
            "# Body\n"
        )

        assert _format(source) == source

    def test_format_normalizes_body_after_frontmatter(self) -> None:
        """The body is canonicalized while the frontmatter stays identical."""
        source = "---\n" "title:   Spaced\n" "---\n" "\n\n" "#   Body\n"
        expected = "---\n" "title:   Spaced\n" "---\n" "\n" "# Body\n"

        assert _format(source) == expected


class TestFencedCode:
    """Fenced code content is copied byte-for-byte."""

    def test_format_preserves_fenced_code_bytes(self) -> None:
        """Indentation and trailing spaces inside a fence are untouched."""
        source = "```python\ndef f():\n    x = 1  \n```\n"

        assert _format(source) == source

    def test_format_preserves_blank_lines_inside_fence(self) -> None:
        """Blank lines inside a fenced block are not collapsed."""
        source = "```text\na\n\nb\n```\n"

        assert _format(source) == source


class TestProse:
    """Prose is never hard-wrapped."""

    def test_format_does_not_hard_wrap_prose(self) -> None:
        """A long single-line paragraph stays on one line."""
        sentence = " ".join(["word"] * 40) + "\n"

        assert _format(sentence) == sentence


class TestGuarantees:
    """The formatter is idempotent and semantics-preserving."""

    def test_format_markdown_is_idempotent(self) -> None:
        """Formatting an already formatted document changes nothing."""
        source = (
            "\n\n#   Title\n\n\n" "* one\n* two\n\n\n" "__bold__ and *italic*\n\n\n"
        )
        once = _format(source)

        assert _format(once) == once

    def test_format_preserves_segmented_structure(self) -> None:
        """Formatting keeps the segmented element structure equivalent."""
        source = (
            "# Title\n\n\n"
            "Paragraph with **bold** and _italic_ and "
            "[link](https://example.com).\n\n\n"
            "- first\n- second\n"
        )

        assert _segment(_format(source)) == _segment(source)
