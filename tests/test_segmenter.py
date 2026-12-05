"""
Segmenter inline HTML tests.

``Paragraph.text`` and ``Heading.text`` carry email-safe inline HTML, not raw
Markdown (ADR-012). These tests assert the segmenter serializes inline token
children into that HTML subset for both parsers.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

from amail_md.core.services.segmenter.engine import segment
from amail_md.infrastructure.adapters.comrak_parser import ComrakParser
from amail_md.infrastructure.adapters.markdown_parser import MarkdownItParser


def _segment(parser: object, source: str) -> list[object]:
    """Parse ``source`` with ``parser`` and run the segmenter."""
    return list(segment(parser.parse(source)))  # type: ignore[attr-defined]


class TestParagraphInlineHtml:
    """Paragraph.text is inline HTML, not raw Markdown."""

    def test_paragraph_strong_is_inline_html(self) -> None:
        """A paragraph with bold text stores ``<strong>``, not ``**``."""
        paragraph = _segment(ComrakParser(), "This is **bold** text")[0]

        assert paragraph.text == "This is <strong>bold</strong> text"
        assert "**bold**" not in paragraph.text

    def test_paragraph_emphasis_is_inline_html(self) -> None:
        """A paragraph with emphasis stores ``<em>``, not ``_``/``*``."""
        paragraph = _segment(ComrakParser(), "This is _italic_ text")[0]

        assert paragraph.text == "This is <em>italic</em> text"

    def test_paragraph_strikethrough_is_del_html(self) -> None:
        """GFM strikethrough stores ``<del>``, not ``~~``."""
        paragraph = _segment(ComrakParser(), "This is ~~gone~~ text")[0]

        assert paragraph.text == "This is <del>gone</del> text"
        assert "~~gone~~" not in paragraph.text

    def test_paragraph_code_span_is_code_html(self) -> None:
        """An inline code span stores ``<code>``, not backticks."""
        paragraph = _segment(ComrakParser(), "Run `code` now")[0]

        assert paragraph.text == "Run <code>code</code> now"

    def test_paragraph_nested_formatting_composes(self) -> None:
        """Nested strong/em composes in the stored inline HTML."""
        paragraph = _segment(ComrakParser(), "**a _b_ c**")[0]

        assert paragraph.text == "<strong>a <em>b</em> c</strong>"

    def test_paragraph_escapes_raw_html(self) -> None:
        """Raw HTML in a paragraph is escaped, not passed through."""
        paragraph = _segment(ComrakParser(), "<b>x</b> & y")[0]

        assert paragraph.text == "&lt;b&gt;x&lt;/b&gt; &amp; y"


class TestHeadingInlineHtml:
    """Heading.text is inline HTML, not raw Markdown."""

    def test_heading_strong_is_inline_html(self) -> None:
        """A heading with bold text stores ``<strong>``."""
        heading = _segment(ComrakParser(), "# Head **bold**")[0]

        assert heading.text == "Head <strong>bold</strong>"
        assert heading.level == 1

    def test_heading_code_span_is_code_html(self) -> None:
        """A heading with a code span stores ``<code>``."""
        heading = _segment(ComrakParser(), "## Use `make`")[0]

        assert heading.text == "Use <code>make</code>"
        assert heading.level == 2


class TestSegmenterFallbackParity:
    """The markdown-it fallback produces the same inline HTML."""

    def test_fallback_paragraph_matches_comrak(self) -> None:
        """Both parsers store identical paragraph inline HTML."""
        source = "**bold** and _em_ with `code`"
        comrak = _segment(ComrakParser(), source)[0].text
        fallback = _segment(MarkdownItParser(), source)[0].text

        assert fallback == comrak
        assert fallback == (
            "<strong>bold</strong> and <em>em</em> with <code>code</code>"
        )

    def test_fallback_heading_matches_comrak(self) -> None:
        """Both parsers store identical heading inline HTML."""
        source = "# Head **bold**"
        comrak = _segment(ComrakParser(), source)[0].text
        fallback = _segment(MarkdownItParser(), source)[0].text

        assert fallback == comrak
        assert fallback == "Head <strong>bold</strong>"
