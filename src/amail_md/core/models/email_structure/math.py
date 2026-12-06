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

"""MathBlock email structure element."""

from dataclasses import dataclass

from .base import EmailStructure


@dataclass
class MathBlock(EmailStructure):
    """
    Display math block.

    A paragraph whose trimmed inline content is exactly a ``$$...$$`` sequence
    becomes one ``MathBlock`` instead of a ``Paragraph`` (ADR-017). Inline
    ``$...$`` math stays inside ``Paragraph.text`` / ``Heading.text`` as the
    ``span.math`` wrapper and never creates this element.

    Attributes:
        tex: The authored TeX source without the surrounding ``$$`` delimiters
            and without surrounding whitespace. It is rendered to email-safe
            HTML and to readable plaintext from the same parser.

    """

    tex: str
