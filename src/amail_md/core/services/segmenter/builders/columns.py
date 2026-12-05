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

"""Columns builder: converts GenericToken to Columns EmailStructure."""

from amail_md.core.models.email_structure.column_cell import ColumnCell
from amail_md.core.models.email_structure.columns import Columns
from amail_md.core.ports.generic_token import GenericToken

from ..registry import register_builder


@register_builder("columns")
def build_columns(token: GenericToken) -> Columns:
    """
    Build a Columns from a columns token.

    Args:
        token: A GenericToken of type ``columns``.

    Returns:
        A Columns EmailStructure instance.

    """
    columns = []
    for child in token.children:
        if child.type == "column":
            cell = ColumnCell(width=child.attrs.get("width"))
            cell.line = child.line
            cell.column = child.column
            columns.append(cell)
    return Columns(columns=columns, gap=token.attrs.get("gap", "16px"))
