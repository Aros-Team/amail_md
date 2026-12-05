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

"""Rule: image_alt — checks that images have alt text."""

from __future__ import annotations

from typing import Any

from amail_md.core.models.email_structure.image import Image
from amail_md.core.models.lint.errors import ValidationError


def check(elements: list[Any]) -> list[ValidationError]:
    """
    Check that Image elements have non-empty alt text.

    Missing alt text harms accessibility, so each image without a description
    produces one warning. The finding carries the image's source line and
    column. Images rendered inside a Paragraph or Heading are inspected through
    the element's ``inline_refs``, using the reference's own source position.

    Args:
        elements: List of EmailStructure instances to validate.

    Returns:
        List of ValidationError for images with empty or whitespace-only alt
        text.

    """
    errors: list[ValidationError] = []

    for elem in elements:
        if isinstance(elem, Image) and not elem.alt.strip():
            errors.append(
                ValidationError(
                    line=elem.line,
                    column=elem.column or 1,
                    code="IMAGE_MISSING_ALT",
                    message=f"Image is missing alt text: {elem.src}",
                    suggestion="Add description for accessibility",
                    severity="warning",
                )
            )

        for ref in getattr(elem, "inline_refs", ()):
            if ref.kind == "image" and not ref.alt.strip():
                errors.append(
                    ValidationError(
                        line=ref.line,
                        column=ref.column or 1,
                        code="IMAGE_MISSING_ALT",
                        message=f"Image is missing alt text: {ref.src}",
                        suggestion="Add description for accessibility",
                        severity="warning",
                    )
                )

    return errors
