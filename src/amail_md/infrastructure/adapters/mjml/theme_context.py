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
Render-scoped theme context for MJML node renderers.

The compiler publishes the resolved
:class:`~amail_md.core.models.theme.Theme` for the duration of one
:func:`~amail_md.infrastructure.adapters.mjml.compiler.build_mjml` call. Node
renderers read it through :func:`current_theme`, so the registry signature and
the per-node renderer contract stay unchanged.

The state lives in a :class:`contextvars.ContextVar`, which makes it thread-safe
and task-local: concurrent renders cannot see each other's theme, and a nested
build restores the outer theme when it exits.
"""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar

from amail_md.core.models.theme import Theme

_CURRENT_THEME: ContextVar[Theme | None] = ContextVar(
    "amail_md_mjml_theme", default=None
)


@contextmanager
def use_theme(theme: Theme) -> Generator[None, None, None]:
    """
    Publish ``theme`` to node renderers for the duration of the context.

    The previous value is restored in a ``finally`` block, so nested and
    sequential builds cannot leak theme state.

    Args:
        theme: Resolved theme to expose through :func:`current_theme`.

    Yields:
        ``None``; the theme is read from :func:`current_theme`.

    """
    token = _CURRENT_THEME.set(theme)
    try:
        yield
    finally:
        _CURRENT_THEME.reset(token)


def current_theme() -> Theme:
    """
    Return the theme active for the current render context.

    Returns:
        The theme published by :func:`use_theme`, or the documented
        white-minimal :class:`~amail_md.core.models.theme.Theme` defaults when
        no render is active.

    """
    theme = _CURRENT_THEME.get()
    return theme if theme is not None else Theme()
