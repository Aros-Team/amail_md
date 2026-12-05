"""Tests for source line/column propagation into linter findings."""

from __future__ import annotations

from amail_md import verify_markdown
from amail_md.infrastructure.adapters.markdown_parser import MarkdownItParser


class TestParserPositions:
    """The parser adapter must expose markdown-it source positions."""

    def test_parser_assigns_block_token_lines(self) -> None:
        """Block open tokens map to their one-based source lines."""
        tokens = MarkdownItParser().parse("# Title\n\nParagraph")

        heading = next(token for token in tokens if token.type == "heading_open")
        paragraph = next(token for token in tokens if token.type == "paragraph_open")

        assert (heading.line, heading.column) == (1, 1)
        assert (paragraph.line, paragraph.column) == (3, 1)

    def test_parser_assigns_inline_child_lines(self) -> None:
        """Inline children resolve to the line where their marker starts."""
        tokens = MarkdownItParser().parse("Intro\n\nSee [the page](/page)")
        inline = next(
            token
            for token in tokens
            if token.type == "inline"
            and any(child.type == "link_open" for child in token.children)
        )
        link = next(child for child in inline.children if child.type == "link_open")

        assert link.line == 3

    def test_parser_maps_multiline_link_to_href_line(self) -> None:
        """A link whose href sits on a later line reports that line."""
        tokens = MarkdownItParser().parse("[Click](\n  /page\n)")
        inline = next(token for token in tokens if token.type == "inline")
        link = next(child for child in inline.children if child.type == "link_open")

        assert link.line == 2


class TestDuplicateUrlPositions:
    """Identical URLs must map to their own occurrence, not the first one."""

    def test_duplicate_urls_in_separate_blocks_report_each_line(self) -> None:
        """Two identical relative links in separate paragraphs keep both lines."""
        source = "[Same](/page)\n\nSome text\n\n[Same](/page)"

        errors = verify_markdown(source)

        assert [error.code for error in errors] == [
            "LINK_RELATIVE_URL",
            "LINK_RELATIVE_URL",
        ]
        assert [error.line for error in errors] == [1, 5]

    def test_duplicate_urls_in_one_paragraph_report_each_line(self) -> None:
        """Two identical links on consecutive lines are not collapsed to line 1."""
        source = "[Same](/page)\n[Same](/page)\n"

        errors = verify_markdown(source)

        assert [error.line for error in errors] == [1, 2]


class TestInlinePositions:
    """Inline links and images report the line of their own block."""

    def test_inline_link_and_image_report_their_paragraph_line(self) -> None:
        """A link and an image on the same line both report line 3."""
        source = "# Intro\n\n[Bad](/relative) and ![](/image.png)"

        errors = verify_markdown(source)

        by_code = {error.code: error for error in errors}
        assert by_code["LINK_RELATIVE_URL"].line == 3
        assert by_code["IMAGE_RELATIVE_URL"].line == 3
        assert by_code["IMAGE_MISSING_ALT"].line == 3
        assert all(error.column >= 1 for error in errors)


class TestFrontmatterOffset:
    """Frontmatter lines are added to every body-relative position."""

    def test_frontmatter_offset_applies_to_inline_finding(self) -> None:
        """A finding after a three-line frontmatter reports source line 5."""
        source = "---\ntitle: Test\n---\n\n[Bad](/relative)"

        errors = verify_markdown(source)

        assert len(errors) == 1
        assert errors[0].line == 5


class TestBlockPositions:
    """Block elements report the line where their construct starts."""

    def test_heading_and_code_block_report_their_lines(self) -> None:
        """An empty heading and an unsupported fence report lines 1 and 5."""
        source = "# \n\nSome text\n\n```rust\nfn main() {}\n```"

        errors = verify_markdown(source)

        by_code = {error.code: error for error in errors}
        assert by_code["HEADING_EMPTY"].line == 1
        assert by_code["CODE_BLOCK_UNSUPPORTED"].line == 5
