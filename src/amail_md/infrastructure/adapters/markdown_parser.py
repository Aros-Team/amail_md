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
MarkdownItParser adapter: converts markdown to GenericToken list.

Uses markdown-it-py with attrs_plugin for extended syntax support.

GFM parity: the parser enables the ``tasklists`` and ``footnote`` plugins and
the ``table`` rule so the fallback emits the same GFM state as the comrak
adapter. Because those
plugins shape their tokens differently from comrak, :meth:`parse` normalizes
them into one contract:

- ``list_item_open`` for a task item carries ``class="task-list-item"`` and
  ``checked="true"|"false"``; the plugin's ``<input>`` ``html_inline`` child is
  removed so the state lives in attrs only.
- ``footnote_ref`` (nesting ``0``, no children) carries ``attrs["label"]``.
- A footnote definition is ``footnote_definition_open`` /
  ``footnote_definition_close`` (nesting ``1``/``-1``) around the normal block
  tokens, with ``attrs["label"]`` on both; markdown-it's block wrapper and
  anchors are dropped.

Parser reuse: markdown-it keeps no per-source state on the configured
instance, but sharing a single parser across threads is not part of its
contract. This adapter therefore keeps one lazily built, configured
``MarkdownIt`` per thread in module-level thread-local storage. Every adapter
instance in a thread shares that parser, so the pipeline does not construct a
``MarkdownIt`` per call, while concurrent threads never share parser state.

Source positions: markdown-it exposes a one-based ``token.map`` start line for
block tokens; this adapter copies it into ``GenericToken.line`` (``column`` is
``1`` because markdown-it does not expose columns). Inline children have no
``map`` of their own, so they inherit the parent line and column, then inline
``link_open``/``image`` children are refined to the line where their
``href``/``src`` marker appears inside the parent's raw content. That keeps
repeated URLs on their own line instead of collapsing to the first occurrence.
"""

from __future__ import annotations

import threading

from markdown_it import MarkdownIt
from markdown_it.token import Token
from mdit_py_plugins.attrs import attrs_plugin
from mdit_py_plugins.footnote import footnote_plugin
from mdit_py_plugins.tasklists import tasklists_plugin

from amail_md.core.ports.generic_token import GenericToken

_PARSER_LOCAL = threading.local()


def _thread_parser() -> MarkdownIt:
    """
    Return the configured MarkdownIt instance for the current thread.

    The parser is built and configured on first use in each thread, then
    reused for every subsequent parse in that thread.

    Returns:
        A thread-local ``MarkdownIt`` with ``attrs_plugin``, ``tasklists``,
        ``footnote`` and the GFM ``table`` rule enabled.

    """
    parser: MarkdownIt | None = getattr(_PARSER_LOCAL, "parser", None)
    if parser is None:
        parser = (
            MarkdownIt()
            .use(attrs_plugin)
            .use(tasklists_plugin)
            .use(footnote_plugin)
            # The fallback must mirror comrak's GFM support: the commonmark
            # preset leaves the table rule disabled, which would silently drop
            # every GFM table on the markdown-it path.
            .enable("table")
        )
        _PARSER_LOCAL.parser = parser
    return parser


class MarkdownItParser:
    """
    Markdown parser adapter using markdown-it-py.

    Parses markdown source into a list of GenericToken objects that the
    segmenter engine can consume.

    Instances hold no parser state: the configured ``MarkdownIt`` lives in
    thread-local storage and is built on first use in each thread. Creating an
    adapter is therefore cheap, repeated calls reuse the same parser, and
    concurrent threads parse independently.
    """

    def parse(self, source: str) -> list[GenericToken]:
        """
        Parse markdown source to GenericToken list.

        Safe to call repeatedly and from multiple threads: each thread parses
        with its own configured ``MarkdownIt`` instance.

        Args:
            source: Markdown source string.

        Returns:
            List of GenericToken representing the parsed markdown.

        """
        tokens = _thread_parser().parse(source)
        converted = [self._convert_token(t) for t in tokens]
        self._normalize_gfm_tokens(converted)
        return converted

    def _convert_token(
        self,
        token: Token,
        line: int = 0,
        column: int = 0,
    ) -> GenericToken:
        """
        Convert a markdown-it token to GenericToken.

        Args:
            token: A markdown-it Token object.
            line: One-based line inherited from the parent token when this
                token has no ``map`` of its own.
            column: One-based column inherited from the parent token when this
                token has no ``map`` of its own.

        Returns:
            A GenericToken representation carrying its source position.

        """
        token_line, token_column = self._position(token, line, column)
        attrs = {k: str(v) for k, v in token.attrs.items()} if token.attrs else {}
        meta_label = token.meta.get("label") if token.meta else None
        if meta_label is not None and token.type.startswith("footnote"):
            attrs["label"] = str(meta_label)

        children: list[GenericToken] = []
        if token.children:
            children = [
                self._convert_token(child, token_line, token_column)
                for child in token.children
            ]
            self._refine_inline_children(token, children, token_line)

        return GenericToken(
            type=token.type,
            content=token.content or "",
            attrs=attrs,
            children=children,
            tag=token.tag or "",
            nesting=token.nesting,
            info=token.info or "",
            line=token_line,
            column=token_column,
        )

    def _normalize_gfm_tokens(self, tokens: list[GenericToken]) -> None:
        """
        Normalize markdown-it footnote tokens into the shared GFM contract.

        The ``footnote`` plugin wraps definitions in ``footnote_block_open`` /
        ``footnote_block_close``, names the definition ``footnote_open`` /
        ``footnote_close`` and inserts ``footnote_anchor`` tokens. This method
        drops the wrapper/anchors, renames the definition to
        ``footnote_definition_open`` / ``footnote_definition_close`` and copies
        the label recorded on the open token onto the matching close token.

        Args:
            tokens: Converted top-level tokens, mutated in place.

        """
        normalized: list[GenericToken] = []
        labels: list[str] = []
        for token in tokens:
            if token.type in {
                "footnote_block_open",
                "footnote_block_close",
                "footnote_anchor",
            }:
                continue
            if token.type == "footnote_open":
                token.type = "footnote_definition_open"
                labels.append(token.attrs.get("label", ""))
                normalized.append(token)
                continue
            if token.type == "footnote_close":
                token.type = "footnote_definition_close"
                if labels:
                    token.attrs["label"] = labels.pop()
                normalized.append(token)
                continue
            normalized.append(token)

        tokens[:] = normalized
        self._normalize_task_items(tokens)

    @staticmethod
    def _normalize_task_items(tokens: list[GenericToken]) -> None:
        """
        Move markdown-it task checkbox state from an ``<input>`` into attrs.

        The ``tasklists`` plugin inserts an ``html_inline`` ``<input>`` as the
        first inline child and marks the list item with
        ``class="task-list-item"``. To match comrak, this sets
        ``checked="true"|"false"`` on the ``list_item_open`` and removes the
        input child so the checkbox is never passed through as raw HTML.

        Args:
            tokens: Converted top-level tokens, mutated in place.

        """
        for index, token in enumerate(tokens):
            if token.type != "list_item_open":
                continue
            if "task-list-item" not in token.attrs.get("class", ""):
                continue
            for candidate in tokens[index + 1 :]:
                if candidate.type == "list_item_close":
                    break
                if candidate.type != "inline" or not candidate.children:
                    continue
                first = candidate.children[0]
                if (
                    first.type != "html_inline"
                    or "task-list-item-checkbox" not in first.content
                ):
                    continue
                token.attrs["checked"] = (
                    "true" if 'checked="checked"' in first.content else "false"
                )
                del candidate.children[0]
                break

    @staticmethod
    def _position(
        token: Token, inherited_line: int, inherited_column: int
    ) -> tuple[int, int]:
        """
        Resolve a token's one-based source position.

        markdown-it sets ``map`` only on block tokens, as a zero-based
        ``[start_line, end_line)`` span with no column information. Tokens
        without a map inherit the parent position.

        Args:
            token: A markdown-it Token object.
            inherited_line: Parent line to use when ``token.map`` is unset.
            inherited_column: Parent column to use when ``token.map`` is unset.

        Returns:
            A ``(line, column)`` pair with one-based values.

        """
        if token.map:
            return int(token.map[0]) + 1, 1
        return inherited_line, inherited_column or 1

    def _refine_inline_children(
        self,
        token: Token,
        children: list[GenericToken],
        start_line: int,
    ) -> None:
        """
        Refine inline link and image lines from the parent's raw content.

        Inline children carry no ``map``. They first inherit the line of the
        enclosing inline token; then each ``link_open``/``image`` child moves
        to the line where its ``href``/``src`` marker starts. A moving cursor
        keeps repeated URLs on their own lines.

        Args:
            token: The inline markdown-it token that owns the children.
            children: Converted children, mutated in place.
            start_line: One-based line where the inline content starts.

        """
        if token.type != "inline" or not token.map or not token.content:
            return

        source = token.content
        cursor = 0
        for child in children:
            marker = self._inline_marker(child)
            if not marker:
                continue
            index = source.find(marker, cursor)
            if index < 0:
                continue
            child.line = start_line + source.count("\n", 0, index)
            cursor = index + len(marker)

    @staticmethod
    def _inline_marker(token: GenericToken) -> str:
        """
        Return the raw-content marker that locates an inline child.

        Args:
            token: A converted GenericToken child.

        Returns:
            The ``href`` for links and buttons, the ``src`` for images, or an
            empty string for tokens without a locatable marker.

        """
        if token.type == "image":
            return token.attrs.get("src", "")
        if token.type == "link_open":
            return token.attrs.get("href", "")
        return ""
