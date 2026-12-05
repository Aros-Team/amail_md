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
Parser factory: builds the comrak adapter, the only supported parser.

The ``amail_md_comrak`` PyO3 extension is a mandatory dependency: supported
installs consume a prebuilt wheel or build the crate from source with Rust and
``maturin``. There is no Python fallback and the historical ``AMAIL_PARSER``
environment variable is no longer read (ADR-015).

:func:`get_parser` checks that the extension imports on every call and raises
:class:`ParserUnavailableError` with install/build guidance when it does not.
The check keeps the pipeline stateless and makes a missing wheel fail loudly
instead of silently switching parsers.
"""

from __future__ import annotations

from amail_md.infrastructure.adapters import comrak_parser
from amail_md.infrastructure.adapters.comrak_parser import ComrakParser


class ParserUnavailableError(RuntimeError):
    """Raised when the comrak PyO3 extension cannot be imported."""


def get_parser() -> ComrakParser:
    """
    Build the comrak parser after checking the native extension is importable.

    Returns:
        A ready-to-use :class:`ComrakParser` instance.

    Raises:
        ParserUnavailableError: When ``amail_md_comrak`` cannot be imported,
            usually because ``amail-md-comrak`` is missing or its native wheel
            was not built for this platform.

    """
    if not comrak_parser.comrak_available():
        raise ParserUnavailableError(
            "The comrak Markdown parser is not importable: the "
            f"{comrak_parser.COMRAK_MODULE_NAME!r} extension is missing. "
            "Install the required 'amail-md-comrak' package; on platforms "
            "without a prebuilt wheel, build it from source with a Rust "
            "toolchain and maturin (for example `uv sync` or "
            "`maturin develop --release` inside crates/comrak_parser)."
        )
    return ComrakParser()
