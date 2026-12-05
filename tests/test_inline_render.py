"""
How paragraph and heading inline content renders to email-safe HTML.

Covers the inline HTML model from ADR-012: the segmenter serializes the
parser's inline token children into a small, escaped HTML subset
(``strong``, ``em``, ``del``, ``code``, ``a``, ``img``, ``br``). Text is
HTML-escaped and arbitrary user HTML is never passed through.

Standalone inline elements (a lone image, link or button) are extracted as
their own elements. Mixed content stays one paragraph with every text run
preserved and links/autolinks/images rendered in place; headings never extract
standalone elements.

Both parsers are exercised where practical: the default comrak path through
``markdown_to_email`` and the ``MarkdownItParser`` fallback through the
serializer, to prove parity for the constructs both parsers support.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

from amail_md import markdown_to_email
from amail_md.core.models.email_structure.button import Button
from amail_md.core.models.email_structure.heading import Heading
from amail_md.core.models.email_structure.image import Image
from amail_md.core.models.email_structure.link import Link
from amail_md.core.models.email_structure.paragraph import Paragraph
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.segmenter.engine import segment
from amail_md.core.services.segmenter.inline import (
    serialize_inline,
    serialize_inline_with_refs,
)
from amail_md.infrastructure.adapters.comrak_parser import ComrakParser
from amail_md.infrastructure.adapters.markdown_parser import MarkdownItParser


def _inline_children(parser: object, source: str) -> list[GenericToken]:
    """Return the inline token children produced by ``parser`` for ``source``."""
    tokens = parser.parse(source)  # type: ignore[attr-defined]
    inline = next(t for t in tokens if t.type == "inline")
    return inline.children


def _segment(parser: object, source: str) -> list[object]:
    """Parse ``source`` with ``parser`` and run the segmenter."""
    return list(segment(parser.parse(source)))  # type: ignore[attr-defined]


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


class TestMixedInlineParagraphs:
    """Mixed prose keeps all text and renders inline elements in place."""

    def test_text_with_link_stays_one_paragraph(self) -> None:
        """Text around an inline link must not be discarded."""
        elements = _segment(ComrakParser(), "Visit [our site](https://example.com) now")

        assert len(elements) == 1
        assert type(elements[0]) is Paragraph
        assert elements[0].text == (
            'Visit <a href="https://example.com">our site</a> now'
        )

    def test_text_with_autolink_stays_one_paragraph(self) -> None:
        """Text around URL and email autolinks must be preserved."""
        elements = _segment(
            ComrakParser(), "Visit https://example.com or email x@y.com"
        )

        assert len(elements) == 1
        assert type(elements[0]) is Paragraph
        assert elements[0].text == (
            'Visit <a href="https://example.com">https://example.com</a> '
            'or email <a href="mailto:x@y.com">x@y.com</a>'
        )

    def test_text_with_image_stays_one_paragraph(self) -> None:
        """An image inside prose must stay inline with the surrounding text."""
        elements = _segment(
            ComrakParser(), "Text before ![A cat](https://e.com/a.png) after"
        )

        assert len(elements) == 1
        assert type(elements[0]) is Paragraph
        assert elements[0].text == (
            'Text before <img src="https://e.com/a.png" alt="A cat" '
            'style="max-width:100%;height:auto"> after'
        )

    def test_text_with_button_link_renders_plain_anchor(self) -> None:
        """A button link in prose must be a plain anchor, not a block button."""
        elements = _segment(
            ComrakParser(), "Click [Buy](https://example.com){.button} now"
        )

        assert len(elements) == 1
        assert type(elements[0]) is Paragraph
        assert elements[0].text == 'Click <a href="https://example.com">Buy</a> now'

    def test_inline_image_escapes_src_and_alt(self) -> None:
        """Inline image attributes must be escaped, including quotes."""
        children = _inline_children(
            ComrakParser(), 'Pic ![a"b](https://e.com/a.png?x=1&y=2) end'
        )

        assert serialize_inline(children) == (
            'Pic <img src="https://e.com/a.png?x=1&amp;y=2" alt="a&quot;b" '
            'style="max-width:100%;height:auto"> end'
        )

    def test_mixed_paragraph_end_to_end_keeps_visible_text(self) -> None:
        """The compiled email must still show the words around the link."""
        html = _html("Visit [our site](https://example.com) now")

        assert "Visit " in html
        assert " now" in html
        assert '<a href="https://example.com"' in html


class TestStandaloneInlineExtraction:
    """A lone inline element is still extracted as its own structure."""

    def test_lone_image_builds_image_element(self) -> None:
        """A paragraph that is only an image must produce an Image."""
        elements = _segment(ComrakParser(), "![A cat](https://e.com/a.png)")

        assert len(elements) == 1
        assert type(elements[0]) is Image
        assert elements[0].src == "https://e.com/a.png"
        assert elements[0].alt == "A cat"

    def test_lone_link_builds_link_element(self) -> None:
        """A paragraph that is only a plain link must produce a Link."""
        elements = _segment(ComrakParser(), "[our site](https://example.com)")

        assert len(elements) == 1
        assert type(elements[0]) is Link
        assert elements[0].href == "https://example.com"
        assert elements[0].text == "our site"

    def test_lone_button_builds_button_element(self) -> None:
        """A paragraph that is only a button link must produce a Button."""
        elements = _segment(ComrakParser(), "[Buy](https://example.com){.button}")

        assert len(elements) == 1
        assert type(elements[0]) is Button
        assert elements[0].href == "https://example.com"
        assert elements[0].text == "Buy"

    def test_lone_link_with_surrounding_whitespace_builds_link(self) -> None:
        """Whitespace around a lone link must not turn it into a paragraph."""
        elements = _segment(ComrakParser(), "   [our site](https://example.com)   ")

        assert len(elements) == 1
        assert type(elements[0]) is Link


class TestHeadingMixedInline:
    """Headings never extract standalone elements."""

    def test_heading_with_link_keeps_surrounding_text(self) -> None:
        """A heading with a link must keep its text and heading level."""
        elements = _segment(
            ComrakParser(), "# Visit [our site](https://example.com) now"
        )

        assert len(elements) == 1
        assert type(elements[0]) is Heading
        assert elements[0].level == 1
        assert elements[0].text == (
            'Visit <a href="https://example.com">our site</a> now'
        )

    def test_heading_with_only_link_stays_a_heading(self) -> None:
        """A heading that is only a link must stay a Heading, not a Link."""
        elements = _segment(ComrakParser(), "# [our site](https://example.com)")

        assert len(elements) == 1
        assert type(elements[0]) is Heading
        assert elements[0].text == '<a href="https://example.com">our site</a>'


class TestMixedInlineFallbackParserParity:
    """The markdown-it fallback keeps mixed content identical to comrak."""

    def test_fallback_mixed_link_paragraph_parity(self) -> None:
        """Both parsers keep text and the inline link in one paragraph."""
        source = "Visit [our site](https://example.com) now"

        comrak = _segment(ComrakParser(), source)
        fallback = _segment(MarkdownItParser(), source)

        assert len(fallback) == 1
        assert type(fallback[0]) is Paragraph
        assert fallback[0].text == comrak[0].text
        assert fallback[0].text == (
            'Visit <a href="https://example.com">our site</a> now'
        )

    def test_fallback_mixed_image_paragraph_parity(self) -> None:
        """Both parsers keep text and the inline image in one paragraph."""
        source = "Text before ![A cat](https://e.com/a.png) after"

        comrak = _segment(ComrakParser(), source)
        fallback = _segment(MarkdownItParser(), source)

        assert len(fallback) == 1
        assert type(fallback[0]) is Paragraph
        assert fallback[0].text == comrak[0].text
        assert fallback[0].text == (
            'Text before <img src="https://e.com/a.png" alt="A cat" '
            'style="max-width:100%;height:auto"> after'
        )


class TestInlineRefs:
    """The serializer records typed refs with source positions."""

    def test_serializer_builds_link_ref_with_text_and_position(self) -> None:
        """A link ref must carry its href, visible text and token position."""
        children = _inline_children(ComrakParser(), "[label](/a) end")

        _, refs = serialize_inline_with_refs(children)

        assert len(refs) == 1
        ref = refs[0]
        assert ref.kind == "link"
        assert (ref.href, ref.src, ref.text, ref.alt) == ("/a", "", "label", "")
        assert (ref.line, ref.column) == (1, 1)

    def test_serializer_builds_image_ref_with_alt_and_position(self) -> None:
        """An image ref must carry its src, alt and token position."""
        children = _inline_children(ComrakParser(), "[label](/a) and ![pic](/b.png)")

        _, refs = serialize_inline_with_refs(children)

        assert [ref.kind for ref in refs] == ["link", "image"]
        image = refs[1]
        assert (image.href, image.src, image.text, image.alt) == (
            "",
            "/b.png",
            "",
            "pic",
        )
        assert (image.line, image.column) == (1, 17)

    def test_paragraph_records_refs_for_consecutive_lines(self) -> None:
        """Two links on consecutive lines keep their own line positions."""
        elements = _segment(ComrakParser(), "[Same](/page)\n[Same](/page)\n")

        assert len(elements) == 1
        assert type(elements[0]) is Paragraph
        refs = elements[0].inline_refs
        assert [ref.href for ref in refs] == ["/page", "/page"]
        assert [ref.line for ref in refs] == [1, 2]
        assert [ref.column for ref in refs] == [1, 1]

    def test_heading_records_link_ref(self) -> None:
        """A link inside a heading is recorded on the Heading element."""
        elements = _segment(ComrakParser(), "# Intro [Bad](/relative)")

        assert len(elements) == 1
        assert type(elements[0]) is Heading
        assert len(elements[0].inline_refs) == 1
        ref = elements[0].inline_refs[0]
        assert (ref.kind, ref.href, ref.text) == ("link", "/relative", "Bad")
        assert (ref.line, ref.column) == (1, 9)

    def test_plain_paragraph_has_no_refs(self) -> None:
        """Text without links or images produces an empty ref list."""
        elements = _segment(ComrakParser(), "Just plain text")

        assert elements[0].inline_refs == []

    def test_fallback_parser_records_ref_lines(self) -> None:
        """The markdown-it fallback refines link lines like comrak does."""
        elements = _segment(MarkdownItParser(), "[Same](/page)\n[Same](/page)\n")

        assert [ref.line for ref in elements[0].inline_refs] == [1, 2]
        assert all(ref.column >= 1 for ref in elements[0].inline_refs)
