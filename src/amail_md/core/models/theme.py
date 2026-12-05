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
Resolved email theme configuration.

The theme is the normalized, immutable output of the configurer. It holds the
render settings that the public API applies to the generated email. Frontmatter
is render/theme configuration only: it never carries send metadata such as a
subject, preheader, recipients, or headers.

Supported keys (frontmatter or the ``config`` argument):

- ``font_family``: base font stack for body copy and headings.
- ``h1_font_family``..``h6_font_family``: per-heading stacks that fall back to
  ``font_family`` when omitted.
- ``background_color``, ``text_color``, ``accent_color``: color values.
- ``border_radius``, ``content_width``: CSS length values.
- ``resources-origin``: optional base URL used to turn relative resource paths
  (images, fonts) into absolute URLs.

Headings render bold by default.
"""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

DEFAULT_FONT_FAMILY = "Arial, sans-serif"
DEFAULT_BACKGROUND_COLOR = "#ffffff"
DEFAULT_TEXT_COLOR = "#1a1a1a"
DEFAULT_ACCENT_COLOR = "#2563eb"
DEFAULT_BORDER_RADIUS = "4px"
DEFAULT_CONTENT_WIDTH = "600px"


@dataclass(frozen=True)
class Theme:
    """
    Immutable email theme resolved from frontmatter or ``config``.

    Every field is already normalized: defaults are applied and each heading
    font family falls back to :attr:`font_family`. Headings are bold unless a
    future contract exposes an override.

    Attributes:
        font_family: Base font stack for body copy and headings.
        h1_font_family: Font stack for level-one headings.
        h2_font_family: Font stack for level-two headings.
        h3_font_family: Font stack for level-three headings.
        h4_font_family: Font stack for level-four headings.
        h5_font_family: Font stack for level-five headings.
        h6_font_family: Font stack for level-six headings.
        background_color: Email background color.
        text_color: Default body text color.
        accent_color: Accent color for links and buttons.
        border_radius: Default corner radius for boxed elements.
        content_width: Maximum content width.
        headings_bold: Whether headings render bold (default ``True``).
        resources_origin: Optional base URL for relative resource paths.

    """

    font_family: str = DEFAULT_FONT_FAMILY
    h1_font_family: str = DEFAULT_FONT_FAMILY
    h2_font_family: str = DEFAULT_FONT_FAMILY
    h3_font_family: str = DEFAULT_FONT_FAMILY
    h4_font_family: str = DEFAULT_FONT_FAMILY
    h5_font_family: str = DEFAULT_FONT_FAMILY
    h6_font_family: str = DEFAULT_FONT_FAMILY
    background_color: str = DEFAULT_BACKGROUND_COLOR
    text_color: str = DEFAULT_TEXT_COLOR
    accent_color: str = DEFAULT_ACCENT_COLOR
    border_radius: str = DEFAULT_BORDER_RADIUS
    content_width: str = DEFAULT_CONTENT_WIDTH
    headings_bold: bool = True
    resources_origin: str | None = None

    def resolve_resource(self, path: str) -> str:
        """
        Resolve a resource path against :attr:`resources_origin`.

        Absolute URLs (``https://...``) and protocol-relative URLs
        (``//cdn...``) are returned unchanged. When no origin is configured,
        the path is returned unchanged. Otherwise a relative path is joined to
        the origin, treating the origin as a directory base.

        Args:
            path: Relative or absolute resource path (image, font, etc.).

        Returns:
            The original path when it is absolute or no origin is configured;
            otherwise the origin-joined absolute URL.

        """
        if not path or _is_absolute(path) or not self.resources_origin:
            return path

        origin = self.resources_origin.rstrip("/") + "/"
        return urljoin(origin, path)


def _is_absolute(path: str) -> bool:
    """Return True when a path has a URL scheme or is protocol-relative."""
    return bool(urlsplit(path).scheme) or path.startswith("//")
