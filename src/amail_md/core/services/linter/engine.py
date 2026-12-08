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
Linter engine: executes all active lint rules.

See ADR-008 for the design rationale.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from amail_md.core.models.email_structure.callout import Callout
from amail_md.core.models.email_structure.card import Card
from amail_md.core.models.email_structure.columns import Columns
from amail_md.core.models.lint.errors import ValidationError

from .rules import ACTIVE_RULES


def iter_elements(elements: list[Any]) -> Iterator[Any]:
    """
    Yield every lintable element exactly once, including nested containers.

    Top-level elements are yielded in source order. A
    :class:`~amail_md.core.models.email_structure.columns.Columns` element is
    yielded and then each of its ``ColumnCell.children`` is walked with the same
    helper. A
    :class:`~amail_md.core.models.email_structure.card.Card` or
    :class:`~amail_md.core.models.email_structure.callout.Callout` element is
    yielded and then its ``children`` are walked. Rules therefore see nested
    paragraphs, headings, links, images and code blocks with their own source
    positions. Each element is yielded once, which keeps findings from being
    duplicated.

    Args:
        elements: Top-level EmailStructure instances.

    Yields:
        Each element and, recursively, the elements inside column cells, cards
        and callouts.

    """
    for element in elements:
        yield element
        if isinstance(element, Columns):
            for cell in element.columns:
                yield from iter_elements(cell.children)
        elif isinstance(element, Card | Callout):
            yield from iter_elements(element.children)


class Linter:
    """
    Execute all active lint rules against EmailStructure elements.

    The engine never changes when new rules are added — rules are
    registered in ``rules/__init__.py`` via ``ACTIVE_RULES``. Elements are
    flattened with :func:`iter_elements` first so rules also inspect content
    nested in column cells.
    """

    def run(self, elements: list[Any]) -> list[ValidationError]:
        """
        Run all active rules and collect errors.

        Args:
            elements: List of EmailStructure instances to validate.

        Returns:
            List of ValidationError from all rules (may be empty).

        """
        all_errors: list[ValidationError] = []

        flat = list(iter_elements(elements))
        for rule in ACTIVE_RULES:
            errors = rule(flat)
            all_errors.extend(errors)

        return all_errors
