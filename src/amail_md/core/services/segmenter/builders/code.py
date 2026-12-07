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

"""Code builder: converts a GenericToken fence to a Code EmailStructure."""

from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.code import Code
from amail_md.core.ports.generic_token import GenericToken

from ..registry import register_builder


@register_builder("fence")
def build_code(token: GenericToken) -> EmailStructure:
    """
    Build a Code from a fence token.

    The info string is trimmed and kept verbatim (case preserved) as the
    :class:`Code` language. Every fence, including ``mermaid``, is an ordinary
    code block; the language decides highlighting and whether the standard
    unsupported-language warning applies.

    Args:
        token: A GenericToken of type ``fence``.

    Returns:
        A Code EmailStructure instance.

    """
    language = (token.info.strip() or None) if token.info else None
    return Code(code=token.content, language=language)
