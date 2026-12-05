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
Parser factory: select the comrak adapter or the markdown-it fallback.

Selection is controlled by the ``AMAIL_PARSER`` environment variable:

- ``auto`` (default): use :class:`ComrakParser` when ``amail_md_comrak``
  imports, otherwise fall back to :class:`MarkdownItParser`. Because
  ``amail-md-comrak`` is a default dependency, a regular install resolves to
  the comrak parser; the fallback only applies on platforms where the compiled
  wheel is unavailable.
- ``comrak``: require the comrak adapter and raise
  :class:`ParserUnavailableError` when the extension is missing. An explicit
  request never silently changes parser.
- ``markdown-it``: always use :class:`MarkdownItParser` (tests, debugging and
  the fallback path when the comrak wheel cannot be installed).

Any other value raises :class:`ValueError`. Selection is resolved on every
call, so switching the environment variable takes effect immediately; this
keeps the pipeline stateless and makes benchmarks and tests deterministic.
"""

from __future__ import annotations

import os

from amail_md.infrastructure.adapters import comrak_parser
from amail_md.infrastructure.adapters.comrak_parser import ComrakParser
from amail_md.infrastructure.adapters.markdown_parser import MarkdownItParser

PARSER_ENV = "AMAIL_PARSER"
DEFAULT_PARSER = "auto"
PARSER_CHOICES = ("auto", "comrak", "markdown-it")


class ParserUnavailableError(RuntimeError):
    """Raised when an explicitly requested parser is not available."""


def get_parser(selection: str | None = None) -> MarkdownItParser | ComrakParser:
    """
    Build the parser selected by ``selection`` or ``AMAIL_PARSER``.

    Args:
        selection: Optional explicit choice (``auto``, ``comrak`` or
            ``markdown-it``). When ``None``, ``AMAIL_PARSER`` is read; an unset
            or empty variable means ``auto``.

    Returns:
        A ready-to-use ``MarkdownItParser`` or ``ComrakParser`` instance.

    Raises:
        ParserUnavailableError: When ``comrak`` is requested explicitly and
            ``amail_md_comrak`` cannot be imported.
        ValueError: When the selection is not one of the supported values.

    """
    choice = (selection or os.environ.get(PARSER_ENV) or DEFAULT_PARSER).strip().lower()
    if choice not in PARSER_CHOICES:
        raise ValueError(
            f"Invalid {PARSER_ENV} value {choice!r}; "
            f"expected one of {', '.join(PARSER_CHOICES)}"
        )

    if choice == "markdown-it":
        return MarkdownItParser()
    if choice == "comrak":
        if not comrak_parser.comrak_available():
            raise ParserUnavailableError(
                f"{PARSER_ENV}=comrak requires the "
                f"{comrak_parser.COMRAK_MODULE_NAME!r} extension, "
                "which is not importable"
            )
        return ComrakParser()
    if comrak_parser.comrak_available():
        return ComrakParser()
    return MarkdownItParser()
