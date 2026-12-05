"""
Tests for segmenter link vs button classification.

A ``link_open`` token becomes a Link unless it carries a ``button`` or
``button-*`` class, in which case it becomes a Button. These tests exercise the
classification through the real markdown parser and the segmenter pipeline.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

from amail_md.core.models.email_structure.button import Button
from amail_md.core.models.email_structure.link import Link
from amail_md.core.services.segmenter.engine import segment
from amail_md.infrastructure.adapters.markdown_parser import MarkdownItParser


def _segment(source: str) -> list[object]:
    """Parse markdown and run the segmenter pipeline."""
    parser = MarkdownItParser()
    return list(segment(parser.parse(source)))


class TestSegmenterLinkClassification:
    """Classification of link_open tokens as Link or Button."""

    def test_segment_plain_link_builds_link(self) -> None:
        """A plain markdown link must build a Link, not a Button."""
        elements = _segment("[Visit site](https://example.com)")

        assert len(elements) == 1
        element = elements[0]
        assert type(element) is Link
        assert element.href == "https://example.com"
        assert element.text == "Visit site"

    def test_segment_button_class_builds_button(self) -> None:
        """A link with {.button} must build a Button."""
        elements = _segment("[Buy now](https://example.com/buy){.button}")

        assert len(elements) == 1
        element = elements[0]
        assert type(element) is Button
        assert element.href == "https://example.com/buy"
        assert element.text == "Buy now"
        assert element.variant == "primary"

    def test_segment_button_secondary_class_builds_button(self) -> None:
        """A link with {.button-secondary} must build a secondary Button."""
        elements = _segment("[Learn more](https://example.com){.button-secondary}")

        assert len(elements) == 1
        element = elements[0]
        assert type(element) is Button
        assert element.variant == "secondary"

    def test_segment_button_success_class_builds_button(self) -> None:
        """A link with {.button-success} must build a success Button."""
        elements = _segment("[Done](https://example.com){.button-success}")

        assert len(elements) == 1
        element = elements[0]
        assert type(element) is Button
        assert element.variant == "success"

    def test_segment_button_with_color_builds_button(self) -> None:
        """A {.button} link with a color IAL must keep the custom color."""
        elements = _segment('[Shop sale](https://example.com){.button color="#dc2626"}')

        assert len(elements) == 1
        element = elements[0]
        assert type(element) is Button
        assert element.color == "#dc2626"

    def test_segment_unrelated_class_builds_link(self) -> None:
        """A link with a non-button class must stay a Link."""
        elements = _segment("[Styled](https://example.com){.highlight}")

        assert len(elements) == 1
        element = elements[0]
        assert type(element) is Link
        assert element.href == "https://example.com"

    def test_segment_button_in_class_list_builds_button(self) -> None:
        """A class list containing 'button' must build a Button."""
        elements = _segment("[Wide](https://example.com){.button .wide}")

        assert len(elements) == 1
        element = elements[0]
        assert type(element) is Button
