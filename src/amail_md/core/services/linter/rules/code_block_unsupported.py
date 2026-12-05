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

"""Rule: code_block_unsupported — checks code block languages."""

from __future__ import annotations

from typing import Any

from amail_md.core.models.email_structure.code import Code
from amail_md.core.models.lint.errors import ValidationError
from amail_md.core.services.languages import SUPPORTED_LANGUAGES


def check(elements: list[Any]) -> list[ValidationError]:
    """
    Check that Code elements use a supported language.

    Syntax highlighting is not available for arbitrary languages in email
    clients. The canonical allowlist is
    :data:`amail_md.core.services.languages.SUPPORTED_LANGUAGES`, shared with
    the highlighting adapter so both agree on which fences are supported.
    ``text`` and ``plaintext`` are not highlight languages. A language outside
    the allowlist produces one warning; an unset language produces nothing.

    Args:
        elements: List of EmailStructure instances to validate.

    Returns:
        List of ValidationError for code blocks with an unsupported language.

    """
    errors: list[ValidationError] = []

    for elem in elements:
        if not isinstance(elem, Code) or not elem.language:
            continue

        normalized = elem.language.strip().lower()
        if normalized and normalized not in SUPPORTED_LANGUAGES:
            errors.append(
                ValidationError(
                    line=elem.line,
                    column=elem.column or 1,
                    code="CODE_BLOCK_UNSUPPORTED",
                    message=f"Code block language is not supported: {elem.language}",
                    suggestion=(
                        "Use a language from the supported highlight allowlist, "
                        "or remove the language to render plain code"
                    ),
                    severity="warning",
                )
            )

    return errors
