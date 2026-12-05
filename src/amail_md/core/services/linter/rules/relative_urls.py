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

"""Rule: relative_urls — checks that element URLs are absolute."""

from __future__ import annotations

from typing import Any

from amail_md.core.models.email_structure.button import Button
from amail_md.core.models.email_structure.image import Image
from amail_md.core.models.email_structure.link import Link
from amail_md.core.models.lint.errors import ValidationError

_ABSOLUTE_PREFIXES = ("http://", "https://", "mailto:", "tel:")


def _is_relative(url: str) -> bool:
    """
    Return whether a URL lacks an email-safe absolute scheme.

    Args:
        url: The URL to inspect.

    Returns:
        True when the URL is non-empty and does not start with an absolute
        scheme such as ``https://`` or ``mailto:``.

    """
    return bool(url) and not url.startswith(_ABSOLUTE_PREFIXES)


def _relative_error(
    code: str,
    message: str,
    line: int,
    column: int,
) -> ValidationError:
    """
    Build a relative-URL warning at the element's source position.

    Args:
        code: The lint error code.
        message: Human-readable description including the offending URL.
        line: One-based source line of the offending element.
        column: One-based source column of the offending element.

    Returns:
        A warning-severity ValidationError with the element's position.

    """
    return ValidationError(
        line=line,
        column=column or 1,
        code=code,
        message=message,
        suggestion="Use an absolute URL: https://example.com/page",
        severity="warning",
    )


def check(elements: list[Any]) -> list[ValidationError]:
    """
    Check that Link, Button, and Image elements use absolute URLs.

    Email clients do not resolve relative URLs. All link and button hrefs and
    all image srcs must start with ``http://``, ``https://``, ``mailto:``, or
    ``tel:``. The rule emits one finding per offending element and carries the
    element's source line and column.

    Links and images rendered inside a Paragraph or Heading are inspected
    through the element's ``inline_refs``, so mixed prose and headings are
    linted with the parser position of each individual reference.

    Args:
        elements: List of EmailStructure instances to validate.

    Returns:
        List of ValidationError for elements with relative URLs.

    """
    errors: list[ValidationError] = []

    for elem in elements:
        if isinstance(elem, Link) and _is_relative(elem.href):
            errors.append(
                _relative_error(
                    "LINK_RELATIVE_URL",
                    f"Link '{elem.text}' uses relative URL: {elem.href}",
                    elem.line,
                    elem.column,
                )
            )
        elif isinstance(elem, Button) and _is_relative(elem.href):
            errors.append(
                _relative_error(
                    "BUTTON_RELATIVE_URL",
                    f"Button '{elem.text}' uses relative URL: {elem.href}",
                    elem.line,
                    elem.column,
                )
            )
        elif isinstance(elem, Image) and _is_relative(elem.src):
            errors.append(
                _relative_error(
                    "IMAGE_RELATIVE_URL",
                    f"Image uses relative URL: {elem.src}",
                    elem.line,
                    elem.column,
                )
            )

        for ref in getattr(elem, "inline_refs", ()):
            if ref.kind == "link" and _is_relative(ref.href):
                errors.append(
                    _relative_error(
                        "LINK_RELATIVE_URL",
                        f"Link '{ref.text}' uses relative URL: {ref.href}",
                        ref.line,
                        ref.column,
                    )
                )
            elif ref.kind == "image" and _is_relative(ref.src):
                errors.append(
                    _relative_error(
                        "IMAGE_RELATIVE_URL",
                        f"Image uses relative URL: {ref.src}",
                        ref.line,
                        ref.column,
                    )
                )

    return errors
