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

"""Card email structure element."""

from dataclasses import dataclass, field

from .base import EmailStructure


@dataclass
class Card(EmailStructure):
    """
    Section-level surface that groups ordinary block content.

    A ``card`` is written as a ``::: card`` directive and owns the block
    Markdown between its markers (headings, paragraphs, lists, tables,
    buttons, images, dividers, spacers, code and math). It is a content
    container, not a layout container: it does not replace
    :class:`~amail_md.core.models.email_structure.columns.Columns` and it never
    nests another ``card``, ``callout`` or ``columns`` (the parser keeps a
    nested container literal).

    The MJML renderer emits one section-level ``<mj-section>`` whose surface
    uses the Theme v2 tokens ``surface_color``, ``border_color``,
    ``content_radius`` and ``content_padding``. Children render through the
    shared node registry in source order, with no decorative images or SVG.

    Attributes:
        children: Ordinary block elements inside the card, in source order.

    """

    children: list[EmailStructure] = field(default_factory=list)
