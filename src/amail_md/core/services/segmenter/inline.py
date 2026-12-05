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
walks the flat ``inline`` token children produced by either parser adapter
(comrak or markdown-it), so the output is parser-agnostic.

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
- ``<br>`` for hard line breaks; soft breaks become a newline.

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

from amail_md.core.ports.generic_token import GenericToken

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


def serialize_inline(children: list[GenericToken]) -> str:
    """
    Serialize inline token children into email-safe inline HTML.

    Walks the flat token list emitted by the parser adapters. Formatting tokens
    open and close the allowed tags, text-bearing tokens are escaped, and line
    breaks become a newline (soft) or ``<br>`` (hard). Unknown token types with
    nested children are serialized recursively; everything else is ignored.

    Args:
        children: The ``children`` of a parser ``inline`` token.

    Returns:
        The inline HTML string for the token children.

    """
    parts: list[str] = []
    for token in children:
        _serialize_token(token, parts)
    return "".join(parts)


def _serialize_token(token: GenericToken, parts: list[str]) -> None:
    """
    Append the HTML for one inline token to ``parts``.

    Args:
        token: One inline child token.
        parts: Accumulator for the emitted HTML fragments.

    """
    token_type = token.type

    if token_type in _OPEN_TAGS:
        parts.append(f"<{_OPEN_TAGS[token_type]}>")
        return

    if token_type in _CLOSE_TAGS:
        parts.append(f"</{_CLOSE_TAGS[token_type]}>")
        return

    if token_type == "link_open":
        href = escape(token.attrs.get("href", ""), quote=True)
        parts.append(f'<a href="{href}">')
        return

    if token_type == "text":
        parts.append(escape(token.content, quote=False))
        return

    if token_type == "code_inline":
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
        src = escape(token.attrs.get("src", ""), quote=True)
        alt = escape(token.attrs.get("alt") or token.content, quote=True)
        parts.append(
            f'<img src="{src}" alt="{alt}" style="max-width:100%;height:auto">'
        )
        return

    if token.children:
        for child in token.children:
            _serialize_token(child, parts)
