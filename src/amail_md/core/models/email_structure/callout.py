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

"""Callout email structure element."""

from dataclasses import dataclass, field

from .base import EmailStructure

#: Supported semantic callout variants.
CALLOUT_VARIANTS = ("info", "success", "warning", "error")


@dataclass
class Callout(EmailStructure):
    """
    Section-level tinted notice with a semantic variant and left accent.

    A ``callout`` is written as a ``::: callout [variant]`` directive. It owns
    ordinary block Markdown and renders one section-level ``<mj-section>`` with
    the variant background, a ``4px`` left accent border and
    ``content_padding``; body text uses the theme ``text_color``. The palette
    is semantic and independent of ``accent_color`` so a themed email keeps
    consistent info/success/warning/error colours.

    The variant defaults to ``info`` and must be one of:
    ``info`` (``#EFF6FF`` / ``#2563EB``), ``success`` (``#ECFDF5`` /
    ``#047857``), ``warning`` (``#FFFBEB`` / ``#B45309``) or ``error``
    (``#FEF2F2`` / ``#B91C1C``). Like a card, a callout is section-level and
    may not nest another container (the parser keeps it literal).

    Attributes:
        children: Ordinary block elements inside the callout, in source order.
        variant: Semantic variant, defaulting to ``"info"``.

    """

    children: list[EmailStructure] = field(default_factory=list)
    variant: str = "info"
