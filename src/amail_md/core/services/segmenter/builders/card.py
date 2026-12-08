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
Card builder: converts a ``card`` GenericToken to a Card EmailStructure.

A ``card`` token is atomic and owns the ordinary block tokens of its body. The
builder segments those tokens recursively through the normal segmenter, so
``Card.children`` holds real
:class:`~amail_md.core.models.email_structure.base.EmailStructure` elements
with their authored source positions. No body content is left to the caller.
"""

from amail_md.core.models.email_structure.card import Card
from amail_md.core.ports.generic_token import GenericToken

from ..registry import register_builder


@register_builder("card")
def build_card(token: GenericToken) -> Card:
    """
    Build a Card from a card token, segmenting the body recursively.

    Every block token between the directive markers is segmented with the same
    engine used for the document body, so children are typed elements
    (Heading, Paragraph, List, ...) rather than raw tokens. The card keeps the
    directive's source position and an empty body yields an empty children
    list.

    The lazy import avoids a circular dependency: the engine imports the
    builder package at module load, so ``segment`` is resolved at call time.

    Args:
        token: A GenericToken of type ``card``.

    Returns:
        A Card EmailStructure instance.

    """
    from ..engine import segment

    card = Card(children=segment(token.children))
    card.line = token.line
    card.column = token.column
    return card
