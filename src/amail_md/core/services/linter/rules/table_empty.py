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

"""Rule: table_empty — checks that tables have headers or rows."""

from __future__ import annotations

from typing import Any

from amail_md.core.models.email_structure.table import Table
from amail_md.core.models.lint.errors import ValidationError


def check(elements: list[Any]) -> list[ValidationError]:
    """
    Check that Table elements have at least a header or a data row.

    An empty table renders as an empty box, so a table whose ``headers`` and
    ``rows`` are both empty produces one warning.

    Args:
        elements: List of EmailStructure instances to validate.

    Returns:
        List of ValidationError for tables with no headers and no rows.

    """
    errors: list[ValidationError] = []

    for elem in elements:
        if isinstance(elem, Table) and not elem.headers and not elem.rows:
            errors.append(
                ValidationError(
                    line=elem.line,
                    column=elem.column or 1,
                    code="TABLE_EMPTY",
                    message="Table has no headers or rows",
                    suggestion="Add at least one header or data row",
                    severity="warning",
                )
            )

    return errors
