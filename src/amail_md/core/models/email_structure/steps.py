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

"""Step tracker data component models."""

from dataclasses import dataclass, field

from .base import EmailStructure

#: Supported step states, in tracker order.
STEP_STATES = ("done", "current", "pending")


@dataclass(frozen=True)
class StepItem:
    """
    One immutable step with its derived tracker state.

    The builder derives the state from the GFM task list: ``done`` for a
    checked ``[x]`` item, ``current`` for the first unchecked ``[ ]`` item and
    ``pending`` for the remaining unchecked items. A fully checked list has no
    ``current`` step.

    Attributes:
        text: Visible step text without the checkbox marker, as plain text.
        state: One of ``done``, ``current`` or ``pending``.

    """

    text: str
    state: str


@dataclass
class Steps(EmailStructure):
    """
    Atomic ``steps`` data component rendered as a text-glyph tracker.

    A ``steps`` block is written as a ``::: steps`` directive whose body is one
    GFM task list. It renders inside ``<mj-text>`` as a
    ``role="presentation"`` HTML table with one row per step and never as a
    section, image or SVG.

    Attributes:
        items: Step items in source order.

    """

    items: list[StepItem] = field(default_factory=list)
