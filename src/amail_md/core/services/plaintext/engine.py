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

"""Public entry point for plaintext rendering."""

from __future__ import annotations

from amail_md.core.models.email_structure.base import EmailStructure

from .nodes import render_blocks


def render_plaintext(elements: list[EmailStructure]) -> str:
    """
    Render typed email structure elements to deterministic ``text/plain``.

    The renderer is a pure function of the element tree (ADR-016). It does not
    read the Markdown source and never strips tags from the rendered HTML; it
    walks the same ``EmailStructure`` objects that feed the HTML renderer.

    Output rules:

    - Prose wraps at 72 columns without breaking long words or URLs.
    - Links and buttons render as ``text (URL)``; autolinks are emitted once.
    - Tables use literal tabs between cells and are never wrapped.
    - Code is indented four spaces and is never wrapped.
    - Quotes prefix every line with ``> ``; dividers are ``---``.
    - Columns are flattened in reading order; images render ``alt (src)``.
    - Footnotes render ``[n]`` in the body and as ``[n] <note text>`` at the
      end.
    - The result contains no HTML tags, no Markdown syntax and no ``:::``
      directives, has no leading or trailing blank lines, and ends with exactly
      one newline (an empty document renders as an empty string).

    Args:
        elements: Elements produced by the segmenter for the frontmatter-free
            body. Frontmatter is configuration and is never part of the input.

    Returns:
        The rendered plaintext document.

    """
    rendered = render_blocks(elements)
    return f"{rendered}\n" if rendered else ""
