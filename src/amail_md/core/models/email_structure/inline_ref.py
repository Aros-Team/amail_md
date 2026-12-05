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

"""Inline reference model for links and images embedded in text blocks."""

from dataclasses import dataclass


@dataclass
class InlineRef:
    """
    A link or image embedded in a Paragraph or Heading inline HTML block.

    The inline serializer records one reference per ``link_open`` or ``image``
    parser token it renders, so lint rules can inspect the typed reference and
    report the exact parser-provided source position instead of scanning the
    rendered inline HTML or the original Markdown source.

    Attributes:
        kind: ``"link"`` for an anchor or ``"image"`` for an inline image.
        href: Target URL of a link, or an empty string for an image.
        src: Source URL of an image, or an empty string for a link.
        text: Visible link text, or an empty string for an image.
        alt: Alt text of an image, or an empty string for a link.
        line: One-based source line where the reference marker starts, or
            ``0`` when the parser provides no position.
        column: One-based source column where the reference marker starts, or
            ``0`` when the parser provides no position.

    """

    kind: str
    href: str = ""
    src: str = ""
    text: str = ""
    alt: str = ""
    line: int = 0
    column: int = 0
