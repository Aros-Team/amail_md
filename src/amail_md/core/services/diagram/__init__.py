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
Render simple Mermaid flowcharts as email-safe HTML and readable plaintext.

Public surface:

- :func:`parse_diagram` parses the supported Mermaid subset into a graph and
  raises :class:`DiagramError` for anything outside it.
- :func:`render_diagram_html` renders that graph as a ``role="presentation"``
  table grid with inline styles and arrow glyphs. It never emits an image, SVG,
  script, style block or external reference.
- :func:`diagram_to_text` renders the same graph as one line per edge.
"""

from __future__ import annotations

from .parser import (
    DiagramEdge,
    DiagramError,
    DiagramGraph,
    DiagramNode,
    parse_diagram,
)
from .render import diagram_to_text, render_diagram_html

__all__ = [
    "DiagramEdge",
    "DiagramError",
    "DiagramGraph",
    "DiagramNode",
    "diagram_to_text",
    "parse_diagram",
    "render_diagram_html",
]
