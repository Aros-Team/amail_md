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
ComrakParser adapter: converts the comrak token stream to GenericToken list.

The ``amail_md_comrak`` PyO3 extension (ADR-011) parses Markdown with comrak
and returns a list of plain dicts shaped like markdown-it tokens. This adapter
is the only place that knows that boundary: it imports the extension lazily,
then recursively converts each dict into a :class:`GenericToken` so the Python
segmenter and linter keep working unchanged.

Token contract (produced by the comrak crate):

- ``type``: markdown-it-compatible token type (``heading_open``, ``inline``,
  ``text``, ``link_open``, ``image``, ``fence``, ...).
- ``tag``: HTML tag name (``h1``, ``p``, ``a``, ``img``, ...).
- ``nesting``: ``1`` open, ``0`` self-closing, ``-1`` close.
- ``content``: raw inline source, code literal, alt text or HTML.
- ``attrs``: mapping of string attributes. ``{.button}`` blocks are already
  attached to the preceding ``link_open`` as ``class``/``color``/etc.
  GFM state also travels here:
  task list items are ``list_item_open`` tokens with
  ``class="task-list-item"`` and ``checked="true"|"false"``; footnote
  references are ``footnote_ref`` tokens (nesting ``0``, no children) with
  ``label``; footnote definitions wrap their block children in
  ``footnote_definition_open``/``footnote_definition_close`` (nesting ``1``/
  ``-1``) with ``label``.
- ``info``: fence info string (language) for ``fence`` tokens.
- ``line``/``column``: one-based source position; ``column`` counts UTF-8 bytes.
- ``children``: nested inline children, only populated for ``inline`` tokens.

The extension is optional: importing this module never fails when the comrak
module is missing. Only :meth:`ComrakParser.parse` imports it, and the parser
factory in :mod:`amail_md.infrastructure.adapters.parser` checks availability
before selecting this adapter.
"""

from __future__ import annotations

from importlib import import_module
from typing import Protocol, TypedDict, cast

from amail_md.core.ports.generic_token import GenericToken

COMRAK_MODULE_NAME = "amail_md_comrak"
_COMRAK_MODULE = COMRAK_MODULE_NAME


class _ComrakToken(TypedDict):
    """One token dict returned by ``amail_md_comrak.parse_tokens``."""

    type: str
    tag: str
    nesting: int
    content: str
    attrs: dict[str, str]
    info: str
    line: int
    column: int
    children: list[_ComrakToken]


class _ComrakParserModule(Protocol):
    """Minimal surface of the ``amail_md_comrak`` extension used here."""

    def parse_tokens(self, text: str) -> list[_ComrakToken]:
        """Return the token dicts for ``text``."""
        ...


def comrak_available() -> bool:
    """
    Report whether the comrak PyO3 extension can be imported.

    Used by the parser factory to decide between the comrak adapter and the
    markdown-it fallback. Import failures (missing wheel, ABI mismatch) are
    treated as "not available" so callers can fall back safely.

    Returns:
        ``True`` when ``amail_md_comrak`` imports, ``False`` otherwise.

    """
    try:
        import_module(_COMRAK_MODULE)
    except ImportError:
        return False
    return True


class ComrakParser:
    """
    Markdown parser adapter backed by the comrak PyO3 extension.

    :meth:`parse` imports ``amail_md_comrak`` lazily and converts its token
    dicts into the same :class:`GenericToken` tree that
    :class:`~amail_md.infrastructure.adapters.markdown_parser.MarkdownItParser`
    produces, so builders and linters are parser-agnostic.

    Instances hold no state: every call parses through the extension and
    returns a fresh token tree.
    """

    def parse(self, source: str) -> list[GenericToken]:
        """
        Parse markdown source to a GenericToken list.

        Args:
            source: Markdown source string.

        Returns:
            List of GenericToken with nested inline children, attributes and
            one-based source positions from the comrak extension.

        Raises:
            ImportError: If ``amail_md_comrak`` is not installed.

        """
        comrak = cast(_ComrakParserModule, import_module(_COMRAK_MODULE))
        return [self._convert(token) for token in comrak.parse_tokens(source)]

    @staticmethod
    def _convert(token: _ComrakToken) -> GenericToken:
        """
        Convert one comrak token dict and its descendants to GenericToken.

        Args:
            token: A comrak token mapping with the documented keys.

        Returns:
            The equivalent GenericToken, with recursively converted children.

        """
        return GenericToken(
            type=token["type"],
            content=token["content"],
            attrs=dict(token["attrs"]),
            children=[ComrakParser._convert(child) for child in token["children"]],
            tag=token["tag"],
            nesting=token["nesting"],
            info=token["info"],
            line=token["line"],
            column=token["column"],
        )
