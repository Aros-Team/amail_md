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

"""Rule: paragraph_empty — checks that paragraphs have text."""

from __future__ import annotations

from typing import Any

from amail_md.core.models.email_structure.paragraph import Paragraph
from amail_md.core.models.lint.errors import ValidationError


def check(elements: list[Any]) -> list[ValidationError]:
    """
    Check that Paragraph elements have non-empty text.

    An empty paragraph adds no content and only spacing, so each empty or
    whitespace-only text produces one warning.

    Args:
        elements: List of EmailStructure instances to validate.

    Returns:
        List of ValidationError for paragraphs with empty text.

    """
    errors: list[ValidationError] = []

    for elem in elements:
        if isinstance(elem, Paragraph) and not elem.text.strip():
            errors.append(
                ValidationError(
                    line=elem.line,
                    column=elem.column or 1,
                    code="PARAGRAPH_EMPTY",
                    message="Paragraph has empty text",
                    suggestion="Remove the empty paragraph or add text",
                    severity="warning",
                )
            )

    return errors
