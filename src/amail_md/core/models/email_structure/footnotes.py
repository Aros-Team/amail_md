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

"""Footnotes email structure elements."""

from dataclasses import dataclass, field

from .base import EmailStructure


@dataclass
class Footnote:
    """
    One rendered footnote note.

    Attributes:
        number: One-based number assigned by first-reference order. It is the
            identifier used by both ``#fn-<number>`` (the note) and
            ``#fnref-<number>`` (the reference), so the raw authored label is
            never interpolated into HTML/markup.
        paragraphs: Note content as email-safe inline HTML (ADR-012), one entry
            per source paragraph. Each paragraph is wrapped in ``<p>`` by the
            MJML node; inline tags inside are preserved.

    """

    number: int
    paragraphs: list[str] = field(default_factory=list)


@dataclass
class Footnotes(EmailStructure):
    """
    Ordered footnote section rendered at the end of the document.

    The engine appends a single ``Footnotes`` element after the body elements
    when at least one referenced definition exists. Notes are ordered by their
    assigned ``number`` (first-reference order) and each note links back to its
    superscript reference.

    Attributes:
        notes: Notes in reference order.

    """

    notes: list[Footnote] = field(default_factory=list)
