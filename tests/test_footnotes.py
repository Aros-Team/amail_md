"""
Footnote rendering tests for both parser adapters.

Covers the footnote contract: an inline reference renders as a superscript
link to the note anchor, numbers follow first-reference order, and the note
section is rendered once at the end of the document. Definition content keeps
the inline HTML subset and paragraph structure from ADR-012.

Both parsers are exercised directly (comrak and markdown-it) to prove parity
even when ``AMAIL_PARSER`` selects one of them.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

import pytest

from amail_md.core.models.email_structure.footnotes import Footnote, Footnotes
from amail_md.core.services.segmenter.engine import segment
from amail_md.infrastructure.adapters.comrak_parser import (
    ComrakParser,
    comrak_available,
)
from amail_md.infrastructure.adapters.markdown_parser import MarkdownItParser
from amail_md.infrastructure.adapters.mjml.compiler import compile_mjml

PARSERS = [
    pytest.param(MarkdownItParser, id="markdown-it"),
    pytest.param(
        ComrakParser,
        id="comrak",
        marks=pytest.mark.skipif(
            not comrak_available(), reason="amail_md_comrak is not installed"
        ),
    ),
]


def _elements(parser_class: type, source: str) -> list[object]:
    """Segment ``source`` with ``parser_class``."""
    return segment(parser_class().parse(source))


def _html(parser_class: type, source: str) -> str:
    """Render ``source`` to email HTML with ``parser_class``."""
    return compile_mjml(_elements(parser_class, source))


@pytest.mark.parametrize("parser_class", PARSERS)
def test_footnote_reference_renders_superscript_link(parser_class: type) -> None:
    """A reference renders ``<sup><a href="#fn-1" id="fnref-1">1</a></sup>``."""
    html = _html(parser_class, "Body text[^note]\n\n[^note]: A note.\n")

    assert '<sup><a href="#fn-1" id="fnref-1">1</a></sup>' in html


@pytest.mark.parametrize("parser_class", PARSERS)
def test_multiple_footnotes_number_by_first_reference_order(
    parser_class: type,
) -> None:
    """Numbers follow the first reference, not the definition order."""
    source = (
        "First[^b] and second[^a].\n\n" "[^a]: Alpha note.\n\n" "[^b]: Beta note.\n"
    )
    html = _html(parser_class, source)

    assert '<sup><a href="#fn-1" id="fnref-1">1</a></sup>' in html
    assert '<sup><a href="#fn-2" id="fnref-2">2</a></sup>' in html
    # Beta was referenced first, so it is note 1.
    assert '<li id="fn-1">' in html
    assert "Beta note." in html.split('<li id="fn-1">', 1)[1].split("</li>", 1)[0]


@pytest.mark.parametrize("parser_class", PARSERS)
def test_footnote_section_is_rendered_once_at_the_end(parser_class: type) -> None:
    """The notes section appears once and after the body text."""
    html = _html(parser_class, "Body[^note]\n\n[^note]: The explanation.\n")

    assert html.count("The explanation.") == 1
    assert '<section class="footnotes">' in html
    assert html.index("Body") < html.index('<section class="footnotes">')


@pytest.mark.parametrize("parser_class", PARSERS)
def test_footnote_definition_keeps_inline_formatting_and_paragraphs(
    parser_class: type,
) -> None:
    """Definition content keeps inline emphasis and paragraph breaks."""
    source = (
        "Body[^note]\n\n"
        "[^note]: First **bold** paragraph.\n\n"
        "    Second paragraph.\n"
    )
    html = _html(parser_class, source)

    assert "<strong>bold</strong>" in html
    assert "First <strong>bold</strong> paragraph." in html
    assert "Second paragraph." in html


@pytest.mark.parametrize("parser_class", PARSERS)
def test_footnote_note_links_back_to_its_reference(parser_class: type) -> None:
    """Each note carries a backlink to its reference anchor."""
    html = _html(parser_class, "Body[^note]\n\n[^note]: A note.\n")

    assert '<a href="#fnref-1"' in html


@pytest.mark.parametrize("parser_class", PARSERS)
def test_footnotes_element_is_last(parser_class: type) -> None:
    """The engine appends the Footnotes element after body elements."""
    elements = _elements(parser_class, "Body[^note]\n\n[^note]: A note.\n")

    assert isinstance(elements[-1], Footnotes)
    assert elements[-1] == Footnotes(notes=[Footnote(number=1, paragraphs=["A note."])])


@pytest.mark.parametrize("parser_class", PARSERS)
def test_definition_is_not_rendered_as_a_body_paragraph(parser_class: type) -> None:
    """The definition block is consumed, not emitted inline with the body."""
    elements = _elements(parser_class, "Body[^note]\n\n[^note]: A note.\n")

    body_text = [
        getattr(element, "text", "") for element in elements if hasattr(element, "text")
    ]
    assert "A note." not in " ".join(body_text)
