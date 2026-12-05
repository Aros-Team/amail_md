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

Parser reuse: markdown-it keeps no per-source state on the configured
instance, but sharing a single parser across threads is not part of its
contract. This adapter therefore keeps one lazily built, configured
``MarkdownIt`` per thread in module-level thread-local storage. Every adapter
instance in a thread shares that parser, so the pipeline does not construct a
``MarkdownIt`` per call, while concurrent threads never share parser state.
"""

from __future__ import annotations

import threading

from markdown_it import MarkdownIt
from markdown_it.token import Token
from mdit_py_plugins.attrs import attrs_plugin

from amail_md.core.ports.generic_token import GenericToken

_PARSER_LOCAL = threading.local()


def _thread_parser() -> MarkdownIt:
    """
    Return the configured MarkdownIt instance for the current thread.

    The parser is built and configured on first use in each thread, then
    reused for every subsequent parse in that thread.

    Returns:
        A thread-local ``MarkdownIt`` with ``attrs_plugin`` enabled.

    """
    parser: MarkdownIt | None = getattr(_PARSER_LOCAL, "parser", None)
    if parser is None:
        parser = MarkdownIt().use(attrs_plugin)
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
        return [self._convert_token(t) for t in tokens]

    def _convert_token(self, token: Token) -> GenericToken:
        """
        Convert a markdown-it token to GenericToken.

        Args:
            token: A markdown-it Token object.

        Returns:
            A GenericToken representation.

        """
        attrs = {k: str(v) for k, v in token.attrs.items()} if token.attrs else {}

        children: list[GenericToken] = []
        if token.children:
            children = [self._convert_token(c) for c in token.children]

        return GenericToken(
            type=token.type,
            content=token.content or "",
            attrs=attrs,
            children=children,
            tag=token.tag or "",
            nesting=token.nesting,
            info=token.info or "",
        )
