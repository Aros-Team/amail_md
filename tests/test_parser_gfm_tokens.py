"""
GFM token parity tests shared by the comrak and markdown-it parsers.

Both parser adapters must expose task list state and footnote labels in the
same ``GenericToken`` shape so downstream builders stay parser-agnostic:

- a task item is a ``list_item_open`` with ``class="task-list-item"`` and
  ``checked="true"|"false"``;
- an inline reference is ``footnote_ref`` with ``attrs["label"]`` and no
  children;
- a definition is ``footnote_definition_open`` / ``footnote_definition_close``
  wrapping the normal block tokens, both carrying ``attrs["label"]``.
"""

from __future__ import annotations

import pytest

from amail_md.core.ports.generic_token import GenericToken
from amail_md.infrastructure.adapters.comrak_parser import (
    ComrakParser,
    comrak_available,
)
from amail_md.infrastructure.adapters.markdown_parser import MarkdownItParser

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


def _items(parsed: list[GenericToken]) -> list[GenericToken]:
    """Return every ``list_item_open`` token in document order."""
    return [token for token in parsed if token.type == "list_item_open"]


def _footnote_reference(parsed: list[GenericToken]) -> GenericToken:
    """Return the first ``footnote_ref`` inline child."""
    for token in parsed:
        for child in token.children:
            if child.type == "footnote_ref":
                return child
    raise AssertionError("no footnote_ref token found")


@pytest.mark.parametrize("parser_class", PARSERS)
def test_task_items_carry_checked_state_in_attrs(parser_class: type) -> None:
    """Checked and unchecked items are distinguished by the checked attr."""
    parsed = parser_class().parse("- [x] done\n- [ ] todo\n")

    items = _items(parsed)

    assert len(items) == 2
    assert items[0].attrs["class"] == "task-list-item"
    assert items[0].attrs["checked"] == "true"
    assert items[1].attrs["class"] == "task-list-item"
    assert items[1].attrs["checked"] == "false"


@pytest.mark.parametrize("parser_class", PARSERS)
def test_mixed_task_and_normal_items_keep_distinct_state(parser_class: type) -> None:
    """A normal item shares neither the task class nor the checked attr."""
    parsed = parser_class().parse("- [x] done\n- normal\n")

    items = _items(parsed)

    assert len(items) == 2
    assert items[0].attrs.get("checked") == "true"
    assert "task-list-item" in items[0].attrs.get("class", "")
    assert "checked" not in items[1].attrs
    assert "task-list-item" not in items[1].attrs.get("class", "")


@pytest.mark.parametrize("parser_class", PARSERS)
def test_task_items_do_not_expose_raw_checkbox_html(parser_class: type) -> None:
    """The checkbox state must live in attrs, never as raw ``html_inline``."""
    parsed = parser_class().parse("- [x] done\n")

    inline = next(token for token in parsed if token.type == "inline")

    assert all(
        "task-list-item-checkbox" not in child.content for child in inline.children
    )


@pytest.mark.parametrize("parser_class", PARSERS)
def test_footnote_reference_carries_authored_label(parser_class: type) -> None:
    """A reference emits ``footnote_ref`` with the authored label."""
    parsed = parser_class().parse("Text[^note]\n\n[^note]: A note.\n")

    reference = _footnote_reference(parsed)

    assert reference.nesting == 0
    assert reference.attrs["label"] == "note"
    assert reference.children == []


@pytest.mark.parametrize("parser_class", PARSERS)
def test_footnote_definition_wraps_paragraph_with_label(parser_class: type) -> None:
    """Definitions open and close with the same label around block children."""
    parsed = parser_class().parse("Text[^note]\n\n[^note]: A **note**.\n")

    open_index = next(
        index
        for index, token in enumerate(parsed)
        if token.type == "footnote_definition_open"
    )
    close_index = next(
        index
        for index, token in enumerate(parsed)
        if token.type == "footnote_definition_close"
    )

    open_token = parsed[open_index]
    close_token = parsed[close_index]

    assert open_token.nesting == 1
    assert open_token.attrs["label"] == "note"
    assert close_token.nesting == -1
    assert close_token.attrs["label"] == "note"

    inner_types = [token.type for token in parsed[open_index + 1 : close_index]]
    assert inner_types == ["paragraph_open", "inline", "paragraph_close"]
