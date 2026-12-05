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

"""List email structure element."""

from dataclasses import dataclass, field

from .base import EmailStructure


@dataclass
class List(EmailStructure):
    """
    Ordered or unordered list, including GFM task items.

    Attributes:
        items: List item text as email-safe inline HTML (ADR-012), one entry
            per item. Normal and task items share this list; task state lives
            beside it in ``task_states``.
        ordered: True if ordered list (1, 2, 3...).
        task_states: Per-item checkbox state aligned with ``items``:
            ``True`` for a checked task item, ``False`` for an unchecked task
            item, and ``None`` for a normal item. An empty list means no task
            items. The checkbox is rendered as a text glyph with accessible
            text, never as ``<input>`` or an image.

    """

    items: list[str] = field(default_factory=list)
    ordered: bool = False
    task_states: list[bool | None] = field(default_factory=list)
