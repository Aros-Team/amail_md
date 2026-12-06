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

"""Code builder: converts GenericToken to Code or Diagram EmailStructure."""

from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.code import Code
from amail_md.core.models.email_structure.diagram import Diagram
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.diagram import DiagramError, parse_diagram

from ..registry import register_builder


@register_builder("fence")
def build_code(token: GenericToken) -> EmailStructure:
    """
    Build a Code from a fence token, or a Diagram for a valid ``mermaid`` fence.

    The info string is trimmed and compared case-insensitively. A ``mermaid``
    fence becomes a :class:`Diagram` when its body parses in the supported
    subset; otherwise it falls back to a plain :class:`Code` block with the
    original source and ``language=None`` so no highlighting is attempted and
    no warning is added (ADR-017). Any other fence keeps its language.

    Args:
        token: A GenericToken of type ``fence``.

    Returns:
        A Diagram for valid Mermaid, otherwise a Code EmailStructure instance.

    """
    language = (token.info.strip() or None) if token.info else None
    if language is not None and language.lower() == "mermaid":
        try:
            parse_diagram(token.content)
        except DiagramError:
            return Code(code=token.content, language=None)
        return Diagram(source=token.content)
    return Code(code=token.content, language=language)
