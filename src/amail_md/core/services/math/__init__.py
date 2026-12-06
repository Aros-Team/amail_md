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
Render math as email-safe HTML and readable plaintext (ADR-017).

Public surface:

- :func:`render_math_html` renders a TeX expression to the inline or display
  wrapper. The markup uses only text, ``sup``/``sub``, Unicode and a nested
  presentation table for fractions; it never emits an image, SVG, MathML,
  script, style block or external reference.
- :func:`math_to_text` renders the same expression to readable plaintext.
- :func:`render_inline_text` scans one text run for ``$...$`` math.
- :func:`extract_display_tex` recognizes a paragraph that is only ``$$...$$``.
- :func:`dollar_escape_flags` reports which ``$`` characters are escaped.
"""

from __future__ import annotations

from .inline import (
    dollar_escape_flags,
    extract_display_tex,
    render_inline_text,
)
from .render import math_to_text, render_math_html

__all__ = [
    "dollar_escape_flags",
    "extract_display_tex",
    "math_to_text",
    "render_inline_text",
    "render_math_html",
]
