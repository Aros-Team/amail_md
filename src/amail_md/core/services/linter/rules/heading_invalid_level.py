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

"""Rule: heading_invalid_level — checks that heading levels are 1..6."""

from __future__ import annotations

from typing import Any

from amail_md.core.models.email_structure.heading import Heading
from amail_md.core.models.lint.errors import ValidationError


def check(elements: list[Any]) -> list[ValidationError]:
    """
    Check that every Heading level is in the inclusive range 1..6.

    Email HTML only defines ``h1`` through ``h6``. A heading outside that
    range cannot be rendered consistently, so each invalid level produces one
    error.

    Args:
        elements: List of EmailStructure instances to validate.

    Returns:
        List of ValidationError for headings with a level outside 1..6.

    """
    errors: list[ValidationError] = []

    for elem in elements:
        if isinstance(elem, Heading) and not 1 <= elem.level <= 6:
            errors.append(
                ValidationError(
                    line=elem.line,
                    column=elem.column or 1,
                    code="HEADING_INVALID_LEVEL",
                    message=(f"Heading level {elem.level} is invalid; must be 1-6"),
                    suggestion="Use a heading level between 1 and 6",
                    severity="error",
                )
            )

    return errors
