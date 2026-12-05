"""
RED/GREEN tests for Markdown content extraction into rendered email HTML.

These tests guard against the bug where block opening tokens carry empty
``content`` (markdown-it stores text in the sibling inline token), causing
rendered HTML to lose element content.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

import re

from markdown_it import MarkdownIt
from markdown_it.token import Token

from amail_md import markdown_to_email
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.segmenter.engine import segment
from amail_md.infrastructure.adapters.markdown_parser import MarkdownItParser


def _tokens_from_gfm_table(source: str) -> list[GenericToken]:
    """Parse a markdown table using markdown-it with the table rule enabled."""
    md = MarkdownIt("commonmark").enable("table")
    raw_tokens = md.parse(source)

    def convert(tok: Token) -> GenericToken:
        attrs = {k: str(v) for k, v in tok.attrs.items()} if tok.attrs else {}
        children = [convert(c) for c in tok.children] if tok.children else []
        return GenericToken(
            type=tok.type,
            content=tok.content or "",
            attrs=attrs,
            children=children,
            tag=tok.tag or "",
            nesting=tok.nesting,
            info=tok.info or "",
        )

    return [convert(t) for t in raw_tokens]


class TestMarkdownToEmailContentExtraction:
    """End-to-end content extraction through markdown_to_email."""

    def test_heading_renders_text_content(self) -> None:
        """Heading text must appear in rendered HTML."""
        result = markdown_to_email("# Hello World")

        html = result["html"]
        assert "<h1" in html
        assert "Hello World" in html
        assert "<h1></h1>" not in html

    def test_paragraph_renders_text_content(self) -> None:
        """Paragraph text must appear in rendered HTML."""
        result = markdown_to_email("Hello paragraph")

        html = result["html"]
        assert "Hello paragraph" in html
        assert "<p></p>" not in html

    def test_link_renders_text_and_href(self) -> None:
        """Link must render visible text and href."""
        result = markdown_to_email("[Visit site](https://example.com)")

        html = result["html"]
        assert "Visit site" in html
        assert "https://example.com" in html

    def test_image_renders_src_and_alt(self) -> None:
        """Image must render src and alt text."""
        result = markdown_to_email("![A logo](https://example.com/logo.png)")

        html = result["html"]
        assert "https://example.com/logo.png" in html
        assert 'alt="A logo"' in html

    def test_button_renders_text_and_href(self) -> None:
        """Button-marked link must render visible text and href."""
        result = markdown_to_email("[Buy now](https://example.com/buy){.button}")

        html = result["html"]
        assert "Buy now" in html
        assert "https://example.com/buy" in html

    def test_bullet_list_renders_items(self) -> None:
        """Bullet list items must appear in rendered HTML."""
        result = markdown_to_email("- first\n- second")

        html = result["html"]
        assert "first" in html
        assert "second" in html
        assert "<ul></ul>" not in html

    def test_ordered_list_renders_items(self) -> None:
        """Ordered list items must appear in rendered HTML."""
        result = markdown_to_email("1. one\n2. two")

        html = result["html"]
        assert "one" in html
        assert "two" in html
        assert "<ol></ol>" not in html

    def test_quote_renders_text(self) -> None:
        """Blockquote text must appear in rendered HTML."""
        result = markdown_to_email("> A wise quote")

        html = result["html"]
        assert "A wise quote" in html
        assert "<blockquote></blockquote>" not in html

    def test_code_renders_content(self) -> None:
        """Fenced code content must appear in rendered HTML."""
        result = markdown_to_email("```python\nprint('hi')\n```")

        html = result["html"]
        text = re.sub(r"<[^>]+>", "", html)
        assert "<pre" in html
        assert "print('hi')" in text
        assert "<code></code>" not in html

    def test_divider_renders(self) -> None:
        """Horizontal rule must render as a divider (non-empty output)."""
        result = markdown_to_email("---")

        html = result["html"]
        # Divider renders as an MJML/HTML hr-like structure; must not be empty.
        assert "border-top" in html or "<hr" in html or "mj-divider" in html.lower()


class TestSegmenterContentExtraction:
    """Segmenter-level extraction using real parser tokens."""

    def test_segment_heading_extracts_inline_text(self) -> None:
        """Segmenter must extract heading text from inline child tokens."""
        parser = MarkdownItParser()
        elements = segment(parser.parse("# My heading"))

        assert len(elements) == 1
        heading = elements[0]
        assert heading.text == "My heading"
        assert heading.level == 1

    def test_segment_paragraph_extracts_inline_text(self) -> None:
        """Segmenter must extract paragraph text from inline child tokens."""
        parser = MarkdownItParser()
        elements = segment(parser.parse("Plain paragraph text"))

        assert len(elements) == 1
        paragraph = elements[0]
        assert paragraph.text == "Plain paragraph text"

    def test_segment_link_extracts_text_and_href(self) -> None:
        """Segmenter must extract link text from inline children."""
        parser = MarkdownItParser()
        elements = segment(parser.parse("[Example](https://example.com)"))

        # Paragraph with a standalone link emits the link element.
        link_like = [
            e for e in elements if getattr(e, "href", None) == "https://example.com"
        ]
        assert len(link_like) == 1
        assert link_like[0].text == "Example"

    def test_segment_image_extracts_src_and_alt(self) -> None:
        """Segmenter must extract image alt/src from image token."""
        parser = MarkdownItParser()
        elements = segment(parser.parse("![Alt text](https://example.com/img.png)"))

        images = [
            e
            for e in elements
            if getattr(e, "src", None) == "https://example.com/img.png"
        ]
        assert len(images) == 1
        assert images[0].alt == "Alt text"

    def test_segment_button_extracts_text_and_href(self) -> None:
        """Segmenter must extract button text and href."""
        parser = MarkdownItParser()
        elements = segment(parser.parse("[Go](https://example.com){.button}"))

        buttons = [
            e for e in elements if getattr(e, "href", None) == "https://example.com"
        ]
        assert len(buttons) == 1
        assert buttons[0].text == "Go"

    def test_segment_list_extracts_items(self) -> None:
        """Segmenter must extract list item text from inline tokens."""
        parser = MarkdownItParser()
        elements = segment(parser.parse("- alpha\n- beta"))

        assert len(elements) == 1
        lst = elements[0]
        assert lst.items == ["alpha", "beta"]
        assert lst.ordered is False

    def test_segment_ordered_list_extracts_items(self) -> None:
        """Segmenter must extract ordered list items."""
        parser = MarkdownItParser()
        elements = segment(parser.parse("1. first\n2. second"))

        assert len(elements) == 1
        lst = elements[0]
        assert lst.items == ["first", "second"]
        assert lst.ordered is True

    def test_segment_quote_extracts_text(self) -> None:
        """Segmenter must extract blockquote text from inline tokens."""
        parser = MarkdownItParser()
        elements = segment(parser.parse("> quoted text"))

        assert len(elements) == 1
        quote = elements[0]
        assert quote.text == "quoted text"

    def test_segment_code_extracts_content(self) -> None:
        """Segmenter must extract fenced code content."""
        parser = MarkdownItParser()
        elements = segment(parser.parse("```\ncode line\n```"))

        assert len(elements) == 1
        code = elements[0]
        assert "code line" in code.code

    def test_segment_table_extracts_headers_and_rows(self) -> None:
        """Segmenter must extract table headers and row cell content."""
        tokens = _tokens_from_gfm_table("| Name | Age |\n|---|---|\n| Ana | 30 |")
        elements = segment(tokens)

        assert len(elements) == 1
        table = elements[0]
        assert table.headers == ["Name", "Age"]
        assert table.rows == [["Ana", "30"]]

    def test_segment_divider_produces_element(self) -> None:
        """Segmenter must produce a divider element for hr tokens."""
        parser = MarkdownItParser()
        elements = segment(parser.parse("---"))

        assert len(elements) == 1
        assert elements[0].__class__.__name__ == "Divider"

    def test_segment_spacer_extracts_height(self) -> None:
        """Segmenter must build spacer with configured height."""
        elements = segment([GenericToken(type="spacer", attrs={"height": "32px"})])

        assert len(elements) == 1
        spacer = elements[0]
        assert spacer.__class__.__name__ == "Spacer"
        assert spacer.height == "32px"

    def test_segment_columns_extracts_structure(self) -> None:
        """Segmenter must build columns with their column children."""
        elements = segment(
            [
                GenericToken(
                    type="columns",
                    attrs={"gap": "20px"},
                    children=[
                        GenericToken(type="column", attrs={"width": "50%"}),
                        GenericToken(type="column", attrs={"width": "50%"}),
                    ],
                )
            ]
        )

        assert len(elements) == 1
        columns = elements[0]
        assert columns.__class__.__name__ == "Columns"
        assert columns.gap == "20px"
        assert len(columns.columns) == 2
        assert columns.columns[0].width == "50%"
