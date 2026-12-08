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

"""
Segmenter engine: walks GenericToken list and builds EmailStructure objects.

Uses BUILDER_REGISTRY to dispatch token types to registered builders.

Content extraction follows the comrak token shapes:
- Simple blocks (heading, paragraph): text lives in the sibling ``inline``
  token's children, not on the opening token. Those children are serialized
  into email-safe inline HTML (see :mod:`.inline` and ADR-012), and the links
  and images they contain are recorded on the element as ``inline_refs`` with
  their parser source positions so lint rules can inspect them.
- Container blocks (blockquote, list, table): meaningful content lives in the
  flat token stream between the opening and closing tokens.
- Inline elements (link/button, image): handled from inline children; link
  text is collected from text children between open/close markers.
- ``columns`` is atomic: its builder segments each ``column`` body recursively
  through :func:`segment`, so the engine must not walk those children again.

Footnotes are a two-part construct. Before building body elements the engine
collects ``footnote_definition_open``/``..._close`` blocks and assigns a
number to every ``footnote_ref`` in first-reference order (stored on the token
as ``attrs["number"]``), so the inline serializer can emit safe numeric
anchors. Definitions are skipped in the body walk and then emitted as a single
:class:`~amail_md.core.models.email_structure.footnotes.Footnotes` element at
the end of the document, ordered by number.
"""

from __future__ import annotations

from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.heading import Heading
from amail_md.core.models.email_structure.math import MathBlock
from amail_md.core.models.email_structure.paragraph import Paragraph
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.math import extract_display_tex

from . import builders  # noqa: F401 — forces decorator execution
from .inline import serialize_inline_with_refs
from .registry import BUILDER_REGISTRY

# Block open tokens whose visible content is carried by a sibling inline token.
_TEXT_BLOCK_TYPES = {"heading_open", "paragraph_open"}

# Atomic registered tokens whose builder consumes ``children`` itself. Their
# children must not be walked again by the engine, or column, card, callout and
# data-component bodies would also surface as duplicate top-level elements.
_SELF_CONTAINED_TYPES = {
    "columns",
    "card",
    "callout",
    "kpis",
    "steps",
    "chart",
    "sparkline",
}


def segment(tokens: list[GenericToken]) -> list[EmailStructure]:
    """
    Walk tokens and build EmailStructure objects.

    Iterates through the token list, dispatching registered token types to
    builders.  For block tokens (nesting == 1) the matching close token is
    consumed and the inner tokens are used to extract content before building.

    Every built element is stamped with the source ``line``/``column`` of the
    token it came from, so linter findings can report real positions.

    Args:
        tokens: List of GenericToken from the parser.

    Returns:
        List of EmailStructure objects with source positions.

    """
    elements: list[EmailStructure] = []
    footnotes = _prepare_footnotes(tokens)
    i = 0
    while i < len(tokens):
        i = _consume_token(tokens, i, elements)
    if footnotes is not None:
        element = _build_element(footnotes)
        if getattr(element, "notes", None):
            elements.append(element)
    return elements


def _build_element(token: GenericToken) -> EmailStructure:
    """
    Run the registered builder for a token and stamp its source position.

    Args:
        token: A GenericToken whose type is registered in BUILDER_REGISTRY.

    Returns:
        The built EmailStructure with ``line``/``column`` set from the token.

    """
    element = BUILDER_REGISTRY[token.type](token)
    if token.line:
        element.line = token.line
    if token.column:
        element.column = token.column
    return element


def _prepare_footnotes(tokens: list[GenericToken]) -> GenericToken | None:
    """
    Collect footnote definitions and number references in first-use order.

    Definitions are located and their token ranges marked so the body walk can
    skip them. Every ``footnote_ref`` outside a definition gets an
    ``attrs["number"]`` (``"1"``, ``"2"``, ...) the first time its label is
    seen; repeated references reuse that number. A synthetic ``footnotes``
    token carrying the referenced definition blocks in number order is
    returned for the builder, or ``None`` when no referenced definition
    exists.

    Args:
        tokens: The full parsed token list, mutated in place (reference
            numbers and definition numbers are written to ``attrs``).

    Returns:
        A synthetic ``footnotes`` token, or ``None``.

    """
    definitions: dict[str, tuple[int, int]] = {}
    ranges: list[tuple[int, int]] = []
    for index, token in enumerate(tokens):
        if token.type != "footnote_definition_open":
            continue
        close = _find_close(tokens, index)
        ranges.append((index, close))
        label = token.attrs.get("label", "")
        if label:
            definitions[label] = (index, close)

    if not definitions:
        return None

    skipped = {
        position
        for start, end in ranges
        for position in range(start, min(end, len(tokens) - 1) + 1)
    }

    numbers: dict[str, int] = {}
    for index, token in enumerate(tokens):
        if index in skipped:
            continue
        for child in token.children:
            if child.type != "footnote_ref":
                continue
            label = child.attrs.get("label", "")
            if not label:
                continue
            number = numbers.setdefault(label, len(numbers) + 1)
            child.attrs["number"] = str(number)

    referenced = sorted(
        (number, label) for label, number in numbers.items() if label in definitions
    )
    if not referenced:
        return None

    blocks: list[GenericToken] = []
    for number, label in referenced:
        start, end = definitions[label]
        tokens[start].attrs["number"] = str(number)
        blocks.extend(tokens[start : end + 1])
    return GenericToken(type="footnotes", children=blocks)


def _consume_token(
    tokens: list[GenericToken], index: int, elements: list[EmailStructure]
) -> int:
    """
    Consume one token (or one block) starting at index.

    Args:
        tokens: Full token list.
        index: Current position.
        elements: Accumulator for produced EmailStructure objects.

    Returns:
        Next index to process.

    """
    token = tokens[index]

    if token.type == "footnote_definition_open":
        # Definitions are rendered once in the Footnotes section, never inline.
        return _find_close(tokens, index) + 1

    if token.type in BUILDER_REGISTRY:
        if token.nesting == 1:
            return _consume_block(tokens, index, elements)
        # Self-closing / atomic registered token (hr, fence, image, spacer,
        # columns, card, callout). A builder may consume its children
        # (columns -> cells, card/callout -> blocks), so only walk the children
        # of self-contained-free tokens here.
        element = _build_element(token)
        elements.append(element)
        if token.type not in _SELF_CONTAINED_TYPES and token.children:
            _process_inline_children(token.children, elements)
        return index + 1

    # Non-registered token: surface any inline children (links, images, buttons).
    if token.type == "inline" and token.children:
        _process_inline_children(token.children, elements)
    elif token.children:
        for child in token.children:
            _process_token(child, elements)
    return index + 1


def _consume_block(
    tokens: list[GenericToken], index: int, elements: list[EmailStructure]
) -> int:
    """
    Consume a nesting block (open .. close) and emit its EmailStructure.

    For simple text blocks (heading/paragraph) the inline sibling's content is
    injected into the opening token.  For container blocks (list, quote, table)
    the inner tokens are attached as ``children`` so builders can walk them.

    Args:
        tokens: Full token list.
        index: Index of the opening token.
        elements: Accumulator for produced EmailStructure objects.

    Returns:
        Index of the token after the matching close token.

    """
    open_token = tokens[index]
    close_index = _find_close(tokens, index)
    inner = tokens[index + 1 : close_index]

    if open_token.type in _TEXT_BLOCK_TYPES:
        _build_text_block(open_token, inner, elements)
    else:
        # Container block: expose inner flat tokens as children for the builder.
        if not open_token.children:
            open_token.children = list(inner)
        element = _build_element(open_token)
        elements.append(element)

    return close_index + 1


def _build_text_block(
    open_token: GenericToken,
    inner: list[GenericToken],
    elements: list[EmailStructure],
) -> None:
    """
    Build a heading/paragraph block from its opening token and inner tokens.

    The inline token between open/close carries the content. A paragraph whose
    inline content is exactly one standalone element (an image, or a single
    link/button) is emitted as that element. Every other paragraph becomes one
    text block whose inline children are serialized to email-safe inline HTML,
    so mixed prose keeps every text run and renders links, autolinks and images
    in place instead of discarding the surrounding text.

    Headings never extract standalone elements: they always stay one heading
    with inline HTML, so a lone link inside a heading does not lose the
    heading level.

    Args:
        open_token: The opening token (heading_open or paragraph_open).
        inner: Tokens between open and close (typically a single inline token).
        elements: Accumulator for produced EmailStructure objects.

    """
    inline = next((t for t in inner if t.type == "inline"), None)
    if inline is None:
        element = _build_element(open_token)
        elements.append(element)
        return

    if open_token.type == "paragraph_open":
        display_tex = extract_display_tex(inline.content)
        if display_tex is not None:
            # A paragraph that is only ``$$...$$`` is a display math block,
            # not prose (ADR-017).
            element = MathBlock(tex=display_tex)
            if open_token.line:
                element.line = open_token.line
            if open_token.column:
                element.column = open_token.column
            elements.append(element)
            return

    standalone = None
    if open_token.type == "paragraph_open":
        standalone = _standalone_inline_element(inline.children)

    if standalone is not None:
        # Emit the single standalone element (image/button/link) instead of a
        # paragraph wrapper. Mixed content never reaches this branch, so its
        # text is preserved below.
        _process_inline_children(standalone, elements)
        return

    html, refs = serialize_inline_with_refs(inline.children, raw=inline.content)
    if not open_token.content:
        open_token.content = html
    element = _build_element(open_token)
    if isinstance(element, Heading | Paragraph):
        element.inline_refs = refs
    elements.append(element)


def _standalone_inline_element(
    children: list[GenericToken],
) -> list[GenericToken] | None:
    """
    Return the single standalone element in inline children, if any.

    A standalone element is extracted only when the inline content is exactly
    one element after ignoring leading and trailing whitespace: a lone
    ``image`` or one ``link_open`` whose matching close is the last significant
    token. The link may contain text and inline formatting; it still counts as
    a single element. Anything mixed with other text is not standalone and
    must stay in the paragraph's inline HTML.

    Args:
        children: Inline token children.

    Returns:
        The significant slice holding the single standalone element, or
        ``None`` when the content is mixed or empty.

    """
    start, end = 0, len(children)
    while start < end and _is_whitespace_text(children[start]):
        start += 1
    while end > start and _is_whitespace_text(children[end - 1]):
        end -= 1

    meaningful = children[start:end]
    if not meaningful:
        return None

    first = meaningful[0]
    if len(meaningful) == 1 and first.type == "image":
        return meaningful

    if first.type != "link_open" or first.type not in BUILDER_REGISTRY:
        return None

    depth = 0
    for offset, child in enumerate(meaningful):
        if child.nesting == 1:
            depth += 1
        elif child.nesting == -1:
            depth -= 1
            if depth == 0:
                return meaningful if offset == len(meaningful) - 1 else None
    return None


def _is_whitespace_text(token: GenericToken) -> bool:
    """
    Report whether a token is a text token with only whitespace.

    Args:
        token: One inline child token.

    Returns:
        True for text tokens whose content is empty or whitespace-only.

    """
    return token.type == "text" and not token.content.strip()


def _find_close(tokens: list[GenericToken], open_index: int) -> int:
    """
    Find the matching close token index for a block opening token.

    Args:
        tokens: Full token list.
        open_index: Index of the opening token.

    Returns:
        Index of the matching closing token, or the last index if not found.

    """
    open_type = tokens[open_index].type
    close_type = open_type.replace("_open", "_close")
    depth = 0
    for i in range(open_index, len(tokens)):
        tok = tokens[i]
        if tok.type == open_type and tok.nesting == 1:
            depth += 1
        elif tok.type == close_type and tok.nesting == -1:
            depth -= 1
            if depth == 0:
                return i
    return len(tokens) - 1


def _process_token(token: GenericToken, elements: list[EmailStructure]) -> None:
    """
    Process a single token and its children recursively.

    Args:
        token: The token to process.
        elements: Accumulator for produced EmailStructure objects.

    """
    if token.type in BUILDER_REGISTRY:
        element = _build_element(token)
        elements.append(element)

    if token.children:
        _process_inline_children(token.children, elements)


def _process_inline_children(
    children: list[GenericToken], elements: list[EmailStructure]
) -> None:
    """
    Process inline children, collecting text for open/close pairs.

    When a token with nesting == 1 (open) is followed by text tokens and a
    matching close token, the text content is injected into the open token's
    ``content`` field before building.

    Args:
        children: List of child tokens from an inline token.
        elements: Accumulator for produced EmailStructure objects.

    """
    i = 0
    while i < len(children):
        child = children[i]

        if child.nesting == 1 and child.type in BUILDER_REGISTRY:
            # Collect text from subsequent tokens until close.
            text_parts: list[str] = []
            j = i + 1
            while j < len(children):
                next_child = children[j]
                if next_child.nesting == -1:
                    break
                if next_child.type == "text" and next_child.content:
                    text_parts.append(next_child.content)
                j += 1

            # Inject collected text into the open token.
            if text_parts and not child.content:
                child.content = "".join(text_parts)

            element = _build_element(child)
            elements.append(element)
            i = j + 1  # Skip past the close token.
        else:
            _process_token(child, elements)
            i += 1
