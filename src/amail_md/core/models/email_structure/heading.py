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

"""Heading email structure element."""

from dataclasses import dataclass, field

from .base import EmailStructure
from .inline_ref import InlineRef


@dataclass
class Heading(EmailStructure):
    """
    Section heading (h1-h6).

    Attributes:
        level: Heading level (1-6).
        text: Heading content as email-safe inline HTML (ADR-012). It may
            contain only ``strong``, ``em``, ``del``, ``code``, ``a`` and
            ``br`` tags, plus the ``span.math`` wrapper for inline ``$...$``
            math (ADR-017); all other text is HTML-escaped. Raw Markdown
            markers and arbitrary user HTML are never stored here.
        inline_refs: Links and images rendered inside ``text``, each carrying
            its URL, visible text or alt text, and parser-provided source
            position. Populated by the segmenter's inline serializer so lint
            rules can inspect them without parsing the HTML or source.

    """

    level: int
    text: str
    # Derived metadata: excluded from structural equality because its positions
    # depend on source layout, not on the rendered content.
    inline_refs: list[InlineRef] = field(default_factory=list, compare=False)
