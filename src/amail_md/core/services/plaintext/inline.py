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
Flatten the email-safe inline HTML subset back to plain text.

The segmenter stores ``Paragraph.text``, ``Heading.text``, list items, table
cells and footnote paragraphs as email-safe inline HTML (ADR-012). This module
is the inverse step for plaintext output: it understands only the tags the
serializer can emit and never evaluates or passes through anything else.

Supported inline markup:

- ``strong``, ``em``, ``del`` and ``code`` keep their text and drop the tags.
- ``a`` renders as ``text (href)``; when the visible text already equals the
  URL (autolinks, including ``mailto:`` addresses) the URL is emitted once.
- ``img`` renders as ``alt (src)``, or just ``src`` when ``alt`` is blank.
- ``span.math`` renders readable math from its ``data-tex`` attribute instead of
  its rendered ``sup``/``sub``/table content (ADR-017).
- ``br`` becomes a newline. Prose wrapping then collapses it to one space, as
  required by ADR-016.
- Footnote anchors (``href="#fn-N"``) render as ``[N]`` instead of a link.
- Entities are decoded and text is never HTML-escaped in the output.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser

from amail_md.core.services.math import math_to_text

from .wrap import collapse_whitespace

_IMAGE_MARKDOWN = re.compile(
    r"!\[(?P<alt>[^\]]*)\]\((?P<src>[^)\s]+)(?:\s+\"[^\"]*\")?\)"
)
_LINK_MARKDOWN = re.compile(
    r"\[(?P<text>[^\]]*)\]\((?P<href>[^)\s]+)(?:\s+\"[^\"]*\")?\)"
)
_CODE_SPAN = re.compile(r"`([^`]*)`")
_STRONG_STAR = re.compile(r"\*\*(.+?)\*\*", re.S)
_STRONG_UNDERSCORE = re.compile(r"__(.+?)__", re.S)
_STRIKE = re.compile(r"~~(.+?)~~", re.S)
_EM_STAR = re.compile(r"\*(.+?)\*", re.S)
_EM_UNDERSCORE = re.compile(r"(?<!\w)_([^_]+)_(?!\w)")


def link_to_text(text: str, href: str) -> str:
    """
    Render a link as ``text (URL)`` without duplicating autolinks.

    Args:
        text: Visible link text, already converted to plain text.
        href: Destination URL.

    Returns:
        The link as plain text: the URL once for an autolink, otherwise
        ``text (URL)``; the non-empty side alone when the other is blank.

    """
    label = collapse_whitespace(text)
    target = href.strip()
    if not target:
        return label
    if not label:
        return target
    if label == target:
        return target
    if target.startswith("mailto:") and label == target[len("mailto:") :]:
        return label
    return f"{label} ({target})"


def image_to_text(alt: str, src: str) -> str:
    """
    Render an image as ``alt (src)``, or just ``src`` when ``alt`` is blank.

    Args:
        alt: Alternative text, already converted to plain text.
        src: Image source URL.

    Returns:
        The image as plain text.

    """
    description = collapse_whitespace(alt)
    source = src.strip()
    if description and source:
        return f"{description} ({source})"
    return description or source


def _is_math_span(attributes: dict[str, str | None]) -> bool:
    """Report whether a ``span`` tag is the inline math wrapper."""
    classes = (attributes.get("class") or "").split()
    return "math" in classes and "data-tex" in attributes


class _InlineTextParser(HTMLParser):
    """Collect plain text from the allowed inline HTML subset."""

    def __init__(self) -> None:
        """Enable entity conversion and initialize the text buffers."""
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._anchors: list[tuple[str, list[str]]] = []
        self._math_depth = 0

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        """Open an anchor, math span or emit text for ``br`` and ``img`` tags."""
        name = tag.lower()
        attributes = dict(attrs)
        if self._math_depth:
            if name == "span":
                self._math_depth += 1
            return
        if name == "span" and _is_math_span(attributes):
            self._append(math_to_text(attributes.get("data-tex") or ""))
            self._math_depth = 1
            return
        if name == "a":
            self._anchors.append((attributes.get("href") or "", []))
        elif name == "br":
            self._append("\n")
        elif name == "img":
            self._append(
                image_to_text(
                    attributes.get("alt") or "",
                    attributes.get("src") or "",
                )
            )

    def handle_startendtag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        """Handle a self-closing tag such as ``<br/>`` or ``<img/>``."""
        self.handle_starttag(tag, attrs)
        if tag.lower() in {"a", "span"}:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        """Close an anchor or math span and emit its plaintext form."""
        if self._math_depth:
            if tag.lower() == "span":
                self._math_depth -= 1
            return
        if tag.lower() != "a" or not self._anchors:
            return
        href, chunks = self._anchors.pop()
        label = "".join(chunks).strip()
        if href.startswith("#fn-") and label.isdigit():
            self._append(f"[{label}]")
            return
        self._append(link_to_text(label, href))

    def handle_data(self, data: str) -> None:
        """Append text or decoded entity data to the current buffer."""
        if self._math_depth:
            return
        self._append(data)

    def _append(self, text: str) -> None:
        """Append text to the innermost anchor or to the document parts."""
        if not text:
            return
        if self._anchors:
            self._anchors[-1][1].append(text)
        else:
            self.parts.append(text)


def html_to_text(html: str) -> str:
    """
    Convert the email-safe inline HTML subset to plain text.

    Whitespace is preserved except that ``<br>`` contributes a newline; prose
    wrapping normalizes it later. Unknown tags are ignored and their text is
    kept. Attributes are decoded by the HTML parser, so entities such as
    ``&amp;`` and ``&quot;`` become their literal characters.

    Args:
        html: Inline HTML produced by the segmenter (ADR-012).

    Returns:
        The visible text with links, images and footnote markers expanded.

    """
    parser = _InlineTextParser()
    parser.feed(html)
    parser.close()
    return "".join(parser.parts)


def quote_text_to_plain(text: str) -> str:
    """
    Flatten the authored text the segmenter stores in ``Quote.text``.

    ``Quote.text`` is currently collected verbatim from the parser, so it may
    still contain inline Markdown markers. This helper applies a small,
    deterministic cleanup (images, links, inline code, emphasis and
    strikethrough) so the plaintext contract never leaks Markdown syntax. It is
    not a Markdown parser and does not run the segmenter again.

    Args:
        text: Raw quote content as stored in the element.

    Returns:
        The visible quote text without inline Markdown markers.

    """
    text = _IMAGE_MARKDOWN.sub(
        lambda match: image_to_text(match.group("alt"), match.group("src")),
        text,
    )
    text = _LINK_MARKDOWN.sub(
        lambda match: link_to_text(match.group("text"), match.group("href")),
        text,
    )
    text = _CODE_SPAN.sub(lambda match: match.group(1), text)
    text = _STRONG_STAR.sub(lambda match: match.group(1), text)
    text = _STRONG_UNDERSCORE.sub(lambda match: match.group(1), text)
    text = _STRIKE.sub(lambda match: match.group(1), text)
    text = _EM_STAR.sub(lambda match: match.group(1), text)
    return _EM_UNDERSCORE.sub(lambda match: match.group(1), text)
