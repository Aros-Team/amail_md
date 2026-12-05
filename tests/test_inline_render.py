"""
How paragraph and heading inline content renders to email-safe HTML.

Covers the inline HTML model from ADR-012: the segmenter serializes the
parser's inline token children into a small, escaped HTML subset
(``strong``, ``em``, ``del``, ``code``, ``a``, ``br``). Text is HTML-escaped
and arbitrary user HTML is never passed through.

Both parsers are exercised where practical: the default comrak path through
``markdown_to_email`` and the ``MarkdownItParser`` fallback through the
serializer, to prove parity for the constructs both parsers support.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

from amail_md import markdown_to_email
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.segmenter.engine import segment
from amail_md.core.services.segmenter.inline import serialize_inline
from amail_md.infrastructure.adapters.comrak_parser import ComrakParser
from amail_md.infrastructure.adapters.markdown_parser import MarkdownItParser


def _inline_children(parser: object, source: str) -> list[GenericToken]:
    """Return the inline token children produced by ``parser`` for ``source``."""
    tokens = parser.parse(source)  # type: ignore[attr-defined]
    inline = next(t for t in tokens if t.type == "inline")
    return inline.children


def _html(source: str) -> str:
    """Render markdown to email HTML using the default parser."""
    return markdown_to_email(source)["html"]


class TestInlineFormattingEndToEnd:
    """Inline formatting reaches the compiled email HTML."""

    def test_strong_renders_as_strong_tag(self) -> None:
        """``**bold**`` must render as ``<strong>bold</strong>``."""
        html = _html("This is **bold** text")

        assert "<strong>bold</strong>" in html
        assert "**bold**" not in html

    def test_underscore_emphasis_renders_as_em_tag(self) -> None:
        """``_italic_`` must render as ``<em>italic</em>``."""
        html = _html("This is _italic_ text")

        assert "<em>italic</em>" in html
        assert "_italic_" not in html

    def test_asterisk_emphasis_renders_as_em_tag(self) -> None:
        """``*italic*`` must render as ``<em>italic</em>``."""
        html = _html("This is *italic* text")

        assert "<em>italic</em>" in html

    def test_strikethrough_renders_as_del_tag(self) -> None:
        """GFM ``~~strike~~`` must render as ``<del>strike</del>``."""
        html = _html("This is ~~strike~~ text")

        assert "<del>strike</del>" in html
        assert "~~strike~~" not in html

    def test_code_span_renders_as_code_tag(self) -> None:
        """`` `code` `` must render as ``<code>code</code>``."""
        html = _html("Run `pip install` now")

        assert "<code>pip install</code>" in html
        assert "`pip install`" not in html

    def test_nested_emphasis_composes(self) -> None:
        """``**a _b_ c**`` must compose nested tags in order."""
        html = _html("**a _b_ c**")

        assert "<strong>a <em>b</em> c</strong>" in html

    def test_heading_renders_inline_formatting(self) -> None:
        """Heading text must also carry inline formatting."""
        html = _html("# Head **bold** and `code`")

        assert "<h1>Head <strong>bold</strong> and <code>code</code></h1>" in html


class TestInlineEscaping:
    """User HTML is escaped, never passed through."""

    def test_script_tag_is_escaped_not_passed_through(self) -> None:
        """``<script>`` inline must render as escaped text, never as a real tag."""
        html = _html("before <script>alert(1)</script> after")

        assert "<script>" not in html
        assert "</script>" not in html
        assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html

    def test_ampersand_and_angle_brackets_are_escaped(self) -> None:
        """``&``, ``<`` and ``>`` in text must be HTML-escaped."""
        elements = segment(ComrakParser().parse("a & b < c > d"))

        assert len(elements) == 1
        assert elements[0].text == "a &amp; b &lt; c &gt; d"

    def test_allowed_tags_are_not_escaped(self) -> None:
        """The serializer must emit real allowed tags, not escaped ones."""
        elements = segment(ComrakParser().parse("**bold** and `code`"))

        assert elements[0].text == "<strong>bold</strong> and <code>code</code>"


class TestInlineLinksAndBreaks:
    """Links, autolinks and line breaks in the inline HTML model."""

    def test_inline_link_serializes_with_href(self) -> None:
        """An inline link child must serialize to an anchor with its href."""
        children = _inline_children(ComrakParser(), "[label](https://example.com)")

        assert serialize_inline(children) == '<a href="https://example.com">label</a>'

    def test_autolink_serializes_with_href(self) -> None:
        """A bare URL autolink must serialize to an anchor with the same href."""
        children = _inline_children(ComrakParser(), "visit https://example.com now")

        assert (
            '<a href="https://example.com">https://example.com</a>'
            in serialize_inline(children)
        )

    def test_email_autolink_uses_mailto(self) -> None:
        """An email autolink must use the ``mailto:`` scheme."""
        children = _inline_children(ComrakParser(), "mail help@example.com now")

        assert '<a href="mailto:help@example.com">help@example.com</a>' in (
            serialize_inline(children)
        )

    def test_hardbreak_renders_as_br(self) -> None:
        """A hard break (two trailing spaces) must render as ``<br>``."""
        elements = segment(ComrakParser().parse("line one  \nline two"))

        assert elements[0].text == "line one<br>line two"

    def test_softbreak_renders_as_newline(self) -> None:
        """A soft break must render as a newline, not ``<br>``."""
        elements = segment(ComrakParser().parse("line one\nline two"))

        assert elements[0].text == "line one\nline two"


class TestInlineFallbackParserParity:
    """The markdown-it fallback produces the same inline HTML subset."""

    def test_fallback_strong_and_em_parity(self) -> None:
        """markdown-it must serialize strong/em identically to comrak."""
        source = "**bold** and _em_"
        comrak = _inline_children(ComrakParser(), source)
        fallback = _inline_children(MarkdownItParser(), source)

        assert serialize_inline(comrak) == serialize_inline(fallback)
        assert serialize_inline(fallback) == "<strong>bold</strong> and <em>em</em>"

    def test_fallback_code_span_parity(self) -> None:
        """markdown-it must serialize code spans identically to comrak."""
        source = "run `code` now"
        comrak = _inline_children(ComrakParser(), source)
        fallback = _inline_children(MarkdownItParser(), source)

        assert serialize_inline(comrak) == serialize_inline(fallback)
        assert serialize_inline(fallback) == "run <code>code</code> now"

    def test_fallback_link_parity(self) -> None:
        """markdown-it must serialize inline links identically to comrak."""
        source = "[label](https://example.com)"
        comrak = _inline_children(ComrakParser(), source)
        fallback = _inline_children(MarkdownItParser(), source)

        assert serialize_inline(comrak) == serialize_inline(fallback)

    def test_fallback_escaping_parity(self) -> None:
        """markdown-it must escape raw HTML identically to comrak."""
        source = "before <script>alert(1)</script> after"
        comrak = _inline_children(ComrakParser(), source)
        fallback = _inline_children(MarkdownItParser(), source)

        assert serialize_inline(comrak) == serialize_inline(fallback)
        assert "<script>" not in serialize_inline(fallback)
