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
Render email structure elements to deterministic ``text/plain``.

This service is the plaintext side of the dual output defined by ADR-016. It
walks the typed
:class:`~amail_md.core.models.email_structure.base.EmailStructure` tree
produced by the segmenter and never strips tags from the rendered HTML.
Frontmatter is configuration only and never reaches this stage, because the
caller passes the frontmatter-free body.

The output contract is:

- Prose (headings, paragraphs, list items, quotes, images and buttons) wraps at
  72 columns. Long words and URLs are never broken.
- Links and buttons render as ``text (URL)``; an autolink whose visible text
  already equals the URL (including ``mailto:`` addresses) is emitted once.
- Unordered lists use ``- ``, ordered lists use ``1. ``, ``2. ``, ... and task
  items use ``- ☑ `` (checked) or ``- ☐ `` (unchecked).
- Quotes prefix every line with ``> ``. Dividers render as ``---``. A spacer
  adds one extra blank line and never leaves a leading or trailing blank line.
- Tables list header cells then data rows, with cells joined by one literal
  tab on a single line; rows are never wrapped.
- Code is indented four spaces, keeps blank lines and is never wrapped.
- Columns are flattened in reading (source) order, with one blank line between
  columns.
- Images render ``alt (src)``, or just ``src`` when ``alt`` is blank.
- Footnotes render ``[n]`` in the body and ``[n] <note text>`` at the end, in
  number order.
- The output contains no HTML tags, no Markdown control syntax and no ``:::``
  directives. Blocks are separated by exactly one blank line and the result
  ends with exactly one newline.

Rendering is a pure function of the element tree: the same elements always
produce the same bytes.
"""

from __future__ import annotations

from .engine import render_plaintext

__all__ = ["render_plaintext"]
