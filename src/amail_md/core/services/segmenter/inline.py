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
Inline serializer: parser token children -> email-safe inline HTML.

This module is the single place that turns inline Markdown tokens into the
HTML subset stored in ``Paragraph.text`` and ``Heading.text`` (ADR-012). It
walks the flat ``inline`` token children produced by the comrak adapter, so the
output stays independent of the parser internals.

Alongside the HTML, :func:`serialize_inline_with_refs` records one
:class:`~amail_md.core.models.email_structure.inline_ref.InlineRef` per link
and image it renders. Each ref carries the URL, the visible link text or image
alt text, and the parser-provided ``line``/``column`` of the token, so lint
rules inspect typed references and report real positions without scanning the
rendered HTML or the original Markdown.

Allowed output (the complete subset):

- ``<strong>`` for strong emphasis;
- ``<em>`` for emphasis;
- ``<del>`` for GFM strikethrough (comrak emits ``s_open``/``s_close``, other
  parsers may emit ``del_open``/``del_close``; both map to ``del``);
- ``<code>`` for inline code spans;
- ``<a href="...">`` for links and autolinks (email autolinks use ``mailto:``);
  button-marked links render as plain anchors here, never as block buttons, so
  a button inside prose does not split the paragraph;
- ``<img src="..." alt="..." style="max-width:100%;height:auto">`` for images
  that appear inside mixed inline content; ``src`` and ``alt`` are escaped and
  only inline styles are emitted. A lone image is extracted as an Image
  element before serialization;
- ``<sup><a href="#fn-N" id="fnref-N">N</a></sup>`` for footnote references,
  where ``N`` is the number assigned by the segmenter in first-reference
  order (never the authored label);
- ``<br>`` for hard line breaks; soft breaks become a newline;
- ``<span class="math" role="math" data-tex="...">...</span>`` for inline
  ``$...$`` math (ADR-017). The rendered math content is generated only from
  the supported TeX subset; ``data-tex`` keeps the escaped source for the
  plaintext renderer.

Footnote references only render when the segmenter has attached a numeric
``number`` attr to the ``footnote_ref`` token; direct serialization of a raw
parser stream therefore leaves them out rather than emitting an unsafe id
derived from the author's label.

Escaping policy: every piece of text content (including raw ``html_inline``
tokens and code spans) is HTML-escaped for ``&``, ``<`` and ``>``. Attribute
values are escaped including quotes. Arbitrary user HTML is therefore never
passed through; only the tags listed above are emitted.
"""

from __future__ import annotations

from html import escape

from amail_md.core.models.email_structure.inline_ref import InlineRef
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.math import dollar_escape_flags, render_inline_text

# Opening format tokens mapped to the tag they emit.
_OPEN_TAGS = {
    "strong_open": "strong",
    "em_open": "em",
    "s_open": "del",
    "del_open": "del",
}

# Closing format tokens mapped to the tag they close.
_CLOSE_TAGS = {
    "strong_close": "strong",
    "em_close": "em",
    "s_close": "del",
    "del_close": "del",
    "link_close": "a",
}


def serialize_inline(
    children: list[GenericToken],
    raw: str | None = None,
) -> str:
    r"""
    Serialize inline token children into email-safe inline HTML.

    Walks the flat token list emitted by the parser adapters. Formatting tokens
    open and close the allowed tags, text-bearing tokens are escaped, and line
    breaks become a newline (soft) or ``<br>`` (hard). Inline ``$...$`` math is
    converted to a ``span.math`` wrapper when ``raw`` supplies the parser's raw
    inline content, which preserves ``\$`` escapes. Unknown token types with
    nested children are serialized recursively; everything else is ignored.

    Args:
        children: The ``children`` of a parser ``inline`` token.
        raw: The inline token's raw content, used to distinguish escaped
            dollar signs. ``None`` treats every ``$`` as unescaped.

    Returns:
        The inline HTML string for the token children.

    """
    html, _ = serialize_inline_with_refs(children, raw=raw)
    return html


def serialize_inline_with_refs(
    children: list[GenericToken],
    raw: str | None = None,
) -> tuple[str, list[InlineRef]]:
    """
    Serialize inline children and record every link and image reference.

    The same walk that produces the inline HTML also builds one
    :class:`~amail_md.core.models.email_structure.inline_ref.InlineRef` per
    ``link_open`` and ``image`` token. Each ref carries the URL, the visible
    link text or image alt text, and the parser-provided ``line``/``column`` of
    the token that started it, so lint rules report real source positions
    without parsing the rendered HTML or the original Markdown.

    Args:
        children: The ``children`` of a parser ``inline`` token.
        raw: The inline token's raw content, used to pair escaped dollar signs
            with the text tokens. ``None`` disables escape tracking.

    Returns:
        A ``(html, refs)`` tuple: the inline HTML for the token children and the
        references in source order.

    """
    flags = _escape_flags(children, raw)
    cursor = _EscapeCursor(flags)
    parts: list[str] = []
    refs: list[InlineRef] = []
    open_links: list[InlineRef] = []
    for token in children:
        _serialize_token(token, parts, refs, open_links, cursor)
    return "".join(parts), refs


class _EscapeCursor:
    """Consume escaped-dollar flags in source order across text tokens."""

    def __init__(self, flags: list[bool]) -> None:
        """Store the flags and start at the first one."""
        self._flags = flags
        self._index = 0

    def next(self) -> bool:
        """Return the next flag, or ``False`` when the flags are exhausted."""
        if self._index < len(self._flags):
            flag = self._flags[self._index]
            self._index += 1
            return flag
        return False


def _escape_flags(
    children: list[GenericToken],
    raw: str | None,
) -> list[bool]:
    """Return escape flags only when they align with the text dollar count."""
    if raw is None:
        return []
    flags = dollar_escape_flags(raw)
    if len(flags) != _count_text_dollars(children):
        return []
    return flags


def _count_text_dollars(children: list[GenericToken]) -> int:
    """Count dollar signs in the text tokens of an inline token tree."""
    total = 0
    for token in children:
        if token.type == "text":
            total += token.content.count("$")
        if token.children:
            total += _count_text_dollars(token.children)
    return total


def _take_flags(text: str, cursor: _EscapeCursor) -> list[bool]:
    """Consume one escape flag per dollar sign in ``text``."""
    flags: list[bool] = []
    for char in text:
        if char == "$":
            flags.append(cursor.next())
    return flags


def _serialize_token(
    token: GenericToken,
    parts: list[str],
    refs: list[InlineRef],
    open_links: list[InlineRef],
    cursor: _EscapeCursor,
) -> None:
    """
    Append the HTML for one inline token and record any reference it starts.

    Args:
        token: One inline child token.
        parts: Accumulator for the emitted HTML fragments.
        refs: Accumulator for link and image references, in source order.
        open_links: Stack of links whose visible text is still being collected.
        cursor: Escape-flag cursor shared by every text token in the walk.

    """
    token_type = token.type

    if token_type in _OPEN_TAGS:
        parts.append(f"<{_OPEN_TAGS[token_type]}>")
        return

    if token_type == "link_close":
        if open_links:
            open_links.pop()
        parts.append("</a>")
        return

    if token_type in _CLOSE_TAGS:
        parts.append(f"</{_CLOSE_TAGS[token_type]}>")
        return

    if token_type == "link_open":
        href = token.attrs.get("href", "")
        open_links.append(
            InlineRef(
                kind="link",
                href=href,
                line=token.line,
                column=token.column,
            )
        )
        refs.append(open_links[-1])
        parts.append(f'<a href="{escape(href, quote=True)}">')
        return

    if token_type == "text":
        if open_links:
            open_links[-1].text += token.content
        flags = _take_flags(token.content, cursor)
        parts.append(render_inline_text(token.content, flags))
        return

    if token_type == "code_inline":
        if open_links:
            open_links[-1].text += token.content
        parts.append(f"<code>{escape(token.content, quote=False)}</code>")
        return

    if token_type == "html_inline":
        # Raw HTML is rendered as escaped text, never passed through.
        parts.append(escape(token.content, quote=False))
        return

    if token_type == "softbreak":
        parts.append("\n")
        return

    if token_type == "hardbreak":
        parts.append("<br>")
        return

    if token_type == "footnote_ref":
        number = token.attrs.get("number")
        if number:
            parts.append(
                f'<sup><a href="#fn-{number}" '
                f'id="fnref-{number}">{escape(number, quote=False)}</a></sup>'
            )
        return

    if token_type == "image":
        # Mixed inline content keeps the image in place as an inline <img>.
        # Lone images are extracted as Image elements before this point. Only
        # inline styles are emitted, and both attributes are escaped.
        src = token.attrs.get("src", "")
        alt = token.attrs.get("alt") or token.content
        refs.append(
            InlineRef(
                kind="image",
                src=src,
                alt=alt,
                line=token.line,
                column=token.column,
            )
        )
        parts.append(
            f'<img src="{escape(src, quote=True)}" '
            f'alt="{escape(alt, quote=True)}" '
            f'style="max-width:100%;height:auto">'
        )
        return

    if token.children:
        for child in token.children:
            _serialize_token(child, parts, refs, open_links, cursor)
