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

"""Rule: link_empty_text — checks that links have visible text."""

from __future__ import annotations

from typing import Any

from amail_md.core.models.email_structure.link import Link
from amail_md.core.models.lint.errors import ValidationError


def check(elements: list[Any]) -> list[ValidationError]:
    """
    Check that Link elements have non-empty text.

    A link without visible text is a broken call to action, so each empty or
    whitespace-only text produces one error. Links rendered inside a Paragraph
    or Heading are inspected through the element's ``inline_refs``, using the
    reference's own source position.

    Args:
        elements: List of EmailStructure instances to validate.

    Returns:
        List of ValidationError for links with empty text.

    """
    errors: list[ValidationError] = []

    for elem in elements:
        if isinstance(elem, Link) and not elem.text.strip():
            errors.append(
                ValidationError(
                    line=elem.line,
                    column=elem.column or 1,
                    code="LINK_EMPTY_TEXT",
                    message="Link has empty text",
                    suggestion="Add text: [text](https://example.com)",
                    severity="error",
                )
            )

        for ref in getattr(elem, "inline_refs", ()):
            if ref.kind == "link" and not ref.text.strip():
                errors.append(
                    ValidationError(
                        line=ref.line,
                        column=ref.column or 1,
                        code="LINK_EMPTY_TEXT",
                        message="Link has empty text",
                        suggestion="Add text: [text](https://example.com)",
                        severity="error",
                    )
                )

    return errors
