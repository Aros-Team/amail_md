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
Columns builder: converts GenericToken to Columns EmailStructure.

A ``columns`` token is atomic and owns its ``column`` children. Each cell's
``children`` are the ordinary block tokens produced by the parser for the cell
body (paragraphs, headings, lists, fences, tables, ...). The builder segments
those tokens recursively through the normal segmenter, so a cell holds real
:class:`~amail_md.core.models.email_structure.base.EmailStructure` elements
with their authored source positions. No cell content is left to the caller.
"""

from amail_md.core.models.email_structure.column_cell import ColumnCell
from amail_md.core.models.email_structure.columns import Columns
from amail_md.core.ports.generic_token import GenericToken

from ..registry import register_builder


@register_builder("columns")
def build_columns(token: GenericToken) -> Columns:
    """
    Build a Columns from a columns token, segmenting each cell body.

    For every ``column`` child, the cell's block tokens are segmented with the
    same engine used for the document body, so ``ColumnCell.children`` contains
    typed elements (Paragraph, Heading, List, ...) rather than raw tokens. The
    authored ``width`` is preserved and the cell keeps the column directive's
    source position. An empty cell yields an empty children list.

    The lazy import avoids a circular dependency: the engine imports the
    builder package at module load, so ``segment`` is resolved at call time.

    Args:
        token: A GenericToken of type ``columns``.

    Returns:
        A Columns EmailStructure instance.

    """
    from ..engine import segment

    columns = []
    for child in token.children:
        if child.type == "column":
            cell = ColumnCell(
                children=segment(child.children),
                width=child.attrs.get("width"),
            )
            cell.line = child.line
            cell.column = child.column
            columns.append(cell)
    return Columns(columns=columns, gap=token.attrs.get("gap", "16px"))
