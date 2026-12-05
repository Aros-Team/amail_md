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

"""Paragraph email structure element."""

from dataclasses import dataclass

from .base import EmailStructure


@dataclass
class Paragraph(EmailStructure):
    """
    Text block. Fallback when no specific element matches.

    Attributes:
        text: Content of the paragraph as email-safe inline HTML (ADR-012).
            It may contain only ``strong``, ``em``, ``del``, ``code``, ``a``
            and ``br`` tags; all other text is HTML-escaped. Raw Markdown
            markers and arbitrary user HTML are never stored here.

    """

    text: str
