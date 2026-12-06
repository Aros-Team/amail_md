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

"""Diagram email structure element."""

from dataclasses import dataclass

from .base import EmailStructure


@dataclass
class Diagram(EmailStructure):
    """
    Flow diagram rendered from a ``mermaid`` fence as email-safe HTML.

    A fenced code block whose info string is ``mermaid`` becomes one
    ``Diagram`` instead of a ``Code`` block (ADR-017). The renderer parses the
    supported Mermaid subset and emits a ``role="presentation"`` table grid with
    inline styles and Unicode arrow glyphs. Unsupported Mermaid never reaches
    this element: the segmenter falls back to a plain :class:`Code` block with
    the original source and no language.

    Attributes:
        source: The exact fence body. The parser strips the fence lines but
            keeps the authored source, including the ``flowchart TD``/``LR``
            header, node declarations and edges.

    """

    source: str
