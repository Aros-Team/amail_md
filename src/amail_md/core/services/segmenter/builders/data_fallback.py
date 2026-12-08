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

"""Shared graceful fallback for malformed data-component bodies."""

from __future__ import annotations

from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.code import Code
from amail_md.core.models.email_structure.heading import Heading
from amail_md.core.models.email_structure.list import List
from amail_md.core.models.email_structure.paragraph import Paragraph
from amail_md.core.models.email_structure.quote import Quote
from amail_md.core.models.email_structure.table import Table


def fallback_list(children: list[EmailStructure]) -> List:
    """
    Return malformed directive content as a readable plain List.

    The parser can promote a ``kpis`` or ``steps`` block whose body is not the
    single list the contract expects. Rebuilding that body as a ``List`` keeps
    every authored line visible and never leaks the ``:::`` markers. A body
    that already is exactly one ``List`` is returned unchanged, so invalid
    items keep their original inline HTML instead of being rewritten.

    Args:
        children: Elements produced by segmenting the directive body.

    Returns:
        The single parsed List when the body is one, otherwise a List built
        from the visible text of the body elements.

    """
    if len(children) == 1 and isinstance(children[0], List):
        return children[0]
    items: list[str] = []
    for child in children:
        if isinstance(child, List):
            items.extend(child.items)
        elif isinstance(child, Paragraph | Heading | Quote):
            items.append(child.text)
        elif isinstance(child, Code):
            items.append(child.code)
        elif isinstance(child, Table):
            if child.headers:
                items.append(" | ".join(child.headers))
            items.extend(" | ".join(row) for row in child.rows)
    return List(items=items)
