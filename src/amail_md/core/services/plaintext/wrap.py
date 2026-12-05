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

"""Deterministic 72-column prose wrapping for plaintext rendering."""

from __future__ import annotations

import textwrap

PROSE_WIDTH = 72
"""Column width used for prose, including any prefix."""


def collapse_whitespace(text: str) -> str:
    """
    Collapse every whitespace run into one space and trim the ends.

    Args:
        text: Text that may contain newlines, tabs or repeated spaces.

    Returns:
        A single-line string with normalized spacing.

    """
    return " ".join(text.split())


def wrap_prose(
    text: str,
    *,
    initial_indent: str = "",
    subsequent_indent: str | None = None,
    width: int = PROSE_WIDTH,
) -> str:
    """
    Wrap prose to ``width`` columns without breaking words or URLs.

    Whitespace is collapsed before wrapping, so soft breaks and ``<br>``
    markers become a single space (ADR-016). Long words and URLs are never
    broken and hyphens are never treated as break points. The prefix counts
    toward ``width``; continuation lines are indented to align under the text.

    Args:
        text: Prose content already converted to plain text.
        initial_indent: Prefix for the first line, such as ``"> "`` or ``"- "``.
        subsequent_indent: Prefix for continuation lines; defaults to spaces
            with the same length as ``initial_indent``.
        width: Maximum line width including the prefix.

    Returns:
        The wrapped text, or an empty string when ``text`` is blank.

    """
    normalized = collapse_whitespace(text)
    if not normalized:
        return ""
    indent = (
        " " * len(initial_indent) if subsequent_indent is None else subsequent_indent
    )
    wrapper = textwrap.TextWrapper(
        width=width,
        initial_indent=initial_indent,
        subsequent_indent=indent,
        break_long_words=False,
        break_on_hyphens=False,
        replace_whitespace=True,
        drop_whitespace=True,
    )
    return "\n".join(wrapper.wrap(normalized))
