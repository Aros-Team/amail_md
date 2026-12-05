# Copyright 2026 Aros Team
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Footnotes builder: converts collected definitions to Footnotes."""

from amail_md.core.models.email_structure.footnotes import Footnote, Footnotes
from amail_md.core.ports.generic_token import GenericToken

from ..inline import serialize_inline
from ..registry import register_builder


def _definition_blocks(
    token: GenericToken,
) -> list[tuple[int | None, list[GenericToken]]]:
    """
    Split flat footnote definition tokens into ``(number, inner)`` pairs.

    The synthetic ``footnotes`` token carries the referenced
    ``footnote_definition_open`` / ``..._close`` blocks concatenated in number
    order. Definitions may nest (for example a list inside a note), so the
    walk tracks depth rather than matching the first close token; the number
    and label are read from the opening token.

    Args:
        token: Synthetic ``footnotes`` token whose children are definition
            blocks.

    Returns:
        One ``(number, inner_tokens)`` tuple per definition, in document order.

    """
    blocks: list[tuple[int | None, list[GenericToken]]] = []
    depth = 0
    number: int | None = None
    current: list[GenericToken] = []
    for child in token.children:
        if child.type == "footnote_definition_open":
            depth += 1
            if depth == 1:
                number = _parse_number(child.attrs.get("number"))
                current = []
                continue
        elif child.type == "footnote_definition_close":
            depth -= 1
            if depth == 0:
                blocks.append((number, current))
                current = []
                number = None
                continue
        if depth > 0:
            current.append(child)
    return blocks


def _parse_number(raw: str | None) -> int | None:
    """
    Parse a definition/reference number attribute.

    Args:
        raw: Attribute value, or ``None``.

    Returns:
        The positive integer, or ``None`` when absent/malformed.

    """
    if raw is None:
        return None
    try:
        number = int(raw)
    except ValueError:
        return None
    return number if number > 0 else None


def _paragraphs(inner: list[GenericToken]) -> list[str]:
    """
    Serialize the inline content of a definition into paragraph strings.

    Args:
        inner: Tokens between a definition open and close.

    Returns:
        One email-safe inline HTML string per ``inline`` token, in order.

    """
    paragraphs = [
        serialize_inline(child.children)
        for child in inner
        if child.type == "inline" and child.children
    ]
    if paragraphs:
        return paragraphs
    return [
        child.content
        for child in inner
        if child.type == "paragraph_open" and child.content
    ]


@register_builder("footnotes")
def build_footnotes(token: GenericToken) -> Footnotes:
    """
    Build the Footnotes section from collected definition blocks.

    Only definitions carrying a numeric ``number`` attr (assigned by the
    engine in first-reference order) are rendered; unreferenced definitions
    are skipped. Each definition keeps its paragraphs and inline formatting.

    Args:
        token: Synthetic ``footnotes`` token containing the referenced
            definition blocks.

    Returns:
        A Footnotes EmailStructure with notes ordered by number.

    """
    notes = [
        Footnote(number=number, paragraphs=_paragraphs(inner))
        for number, inner in _definition_blocks(token)
        if number is not None
    ]
    notes.sort(key=lambda note: note.number)
    return Footnotes(notes=notes)
