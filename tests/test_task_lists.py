"""
Task list rendering tests for both parser adapters.

Covers the email-safe task list contract: checked and unchecked GFM items
render as distinct text glyphs (``☑`` / ``☐``) with accessible labels, never as
``<input>`` or images. Task item text keeps the inline HTML subset from
ADR-012, and a mixed list still renders normal items without a glyph.

Both parsers are exercised directly (comrak and markdown-it), so the suite
proves parity even when ``AMAIL_PARSER`` selects one of them.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

import pytest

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
def test_checked_item_renders_checked_glyph(parser_class: type) -> None:
    """A checked task item renders the ``☑`` glyph with accessible text."""
    html = _html(parser_class, "- [x] ship it\n")

    assert "☑" in html
    assert 'aria-label="Done"' in html


@pytest.mark.parametrize("parser_class", PARSERS)
def test_unchecked_item_renders_unchecked_glyph(parser_class: type) -> None:
    """An unchecked task item renders the ``☐`` glyph with accessible text."""
    html = _html(parser_class, "- [ ] pending\n")

    assert "☐" in html
    assert 'aria-label="Not done"' in html


@pytest.mark.parametrize("parser_class", PARSERS)
def test_task_items_use_glyphs_not_inputs_or_images(parser_class: type) -> None:
    """The checkbox must be a glyph, never an ``<input>`` or an image."""
    html = _html(parser_class, "- [x] done\n- [ ] todo\n")

    assert "<input" not in html
    assert "checkbox" not in html
    assert "<img" not in html


@pytest.mark.parametrize("parser_class", PARSERS)
def test_mixed_task_and_normal_items_keep_normal_item_plain(
    parser_class: type,
) -> None:
    """A normal item in a mixed list carries no checkbox glyph."""
    html = _html(parser_class, "- [x] done\n- plain item\n")

    assert "done" in html
    assert "plain item" in html
    # Only the task item contributes a glyph.
    assert html.count("☑") == 1
    assert "☐" not in html


@pytest.mark.parametrize("parser_class", PARSERS)
def test_task_item_text_keeps_inline_formatting(parser_class: type) -> None:
    """Inline emphasis inside a task item survives as email-safe HTML."""
    html = _html(parser_class, "- [x] **bold** done\n")

    assert "<strong>bold</strong>" in html
    assert "**bold**" not in html


@pytest.mark.parametrize("parser_class", PARSERS)
def test_task_states_are_exposed_on_the_list_model(parser_class: type) -> None:
    """The List model records per-item state, ``None`` for normal items."""
    elements = _elements(parser_class, "- [x] done\n- [ ] todo\n- plain\n")

    task_list = elements[0]
    assert task_list.items == ["done", "todo", "plain"]
    assert task_list.task_states == [True, False, None]
