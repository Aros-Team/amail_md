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
Orchestrator: drives the markdown-to-email pipeline.

Pure functions only — no I/O, no global state.
"""

from __future__ import annotations

from typing import TypedDict

from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.theme import Theme
from amail_md.core.services.segmenter.engine import segment
from amail_md.infrastructure.adapters.mjml.compiler import build_mjml, compile_mjml
from amail_md.infrastructure.adapters.parser import get_parser


class PipelineResult(TypedDict):
    """
    Output of :func:`markdown_to_email_parts`.

    Attributes:
        elements: Typed EmailStructure objects produced by the segmenter.
        mjml: Assembled MJML document, before compilation.
        html: Email-safe HTML rendered by mrml.

    """

    elements: list[EmailStructure]
    mjml: str
    html: str


def markdown_to_email_parts(source: str, theme: Theme | None = None) -> PipelineResult:
    """
    Convert markdown to EmailStructure list, MJML, and HTML.

    This is the internal pipeline orchestrator. It parses the already
    frontmatter-free markdown with the parser selected by
    :func:`~amail_md.infrastructure.adapters.parser.get_parser` (native comrak
    when available, markdown-it otherwise, following ``AMAIL_PARSER``),
    segments into EmailStructure objects, and compiles to MJML/HTML with the
    resolved theme applied.

    Args:
        source: Markdown body (frontmatter already stripped by the caller).
        theme: Resolved theme; ``None`` uses the documented defaults.

    Returns:
        A :class:`PipelineResult` with ``elements``, ``mjml``, and ``html``.

    """
    active_theme = theme if theme is not None else Theme()
    tokens = get_parser().parse(source)
    elements = segment(tokens)
    html = compile_mjml(elements, active_theme)

    return {
        "elements": elements,
        "mjml": build_mjml(elements, active_theme),
        "html": html,
    }
