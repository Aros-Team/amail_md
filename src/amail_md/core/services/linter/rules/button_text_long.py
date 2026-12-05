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

"""Rule: button_text_long — checks button labels fit in a small control."""

from __future__ import annotations

from typing import Any

from amail_md.core.models.email_structure.button import Button
from amail_md.core.models.lint.errors import ValidationError

_MAX_BUTTON_TEXT_LENGTH = 40


def check(elements: list[Any]) -> list[ValidationError]:
    """
    Check that Button text is at most 40 characters long.

    Long labels overflow narrow email buttons and mobile clients. Text of
    exactly 40 characters is accepted; anything longer produces one warning.

    Args:
        elements: List of EmailStructure instances to validate.

    Returns:
        List of ValidationError for buttons with text longer than 40
        characters.

    """
    errors: list[ValidationError] = []

    for elem in elements:
        if isinstance(elem, Button) and len(elem.text) > _MAX_BUTTON_TEXT_LENGTH:
            errors.append(
                ValidationError(
                    line=elem.line,
                    column=elem.column or 1,
                    code="BUTTON_TEXT_LONG",
                    message=(
                        f"Button text is too long: {len(elem.text)} characters "
                        f"(max {_MAX_BUTTON_TEXT_LENGTH})"
                    ),
                    suggestion=("Shorten the button text to 40 characters or fewer"),
                    severity="warning",
                )
            )

    return errors
