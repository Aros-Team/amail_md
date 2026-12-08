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

"""Rating data component model."""

from dataclasses import dataclass

from .base import EmailStructure


@dataclass
class Rating(EmailStructure):
    """
    Atomic ``rating`` data component with a 1-5 score.

    A ``rating`` block is written as a ``::: rating N`` directive with an empty
    body. It renders inside ``<mj-text>`` as five Unicode stars with an
    accessible label, never as an image, SVG or icon font.

    Attributes:
        value: Authored score from 1 to 5, never defaulted.

    """

    value: int
