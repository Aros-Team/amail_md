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

Supported keys (frontmatter or the ``config`` argument), grouped by concern:

- Fonts: ``font_family`` is the base stack; ``h1_font_family``..
  ``h6_font_family`` fall back to it when omitted.
- Typography: ``font_size``, ``line_height``, ``h1_size``..``h6_size``,
  ``heading_line_height`` and ``headings_bold``.
- Spacing: ``content_padding`` (outer card and callouts), ``card_padding``
  (``::: card`` sections), ``block_spacing`` and ``table_cell_padding``.
- Colors: ``background_color``, ``surface_color``, ``text_color``,
  ``muted_color``, ``heading_color``, ``border_color``, ``accent_color``,
  ``button_text_color``, ``table_header_background``, ``quote_background``,
  ``quote_border_color`` and ``code_background``. ``surface_color`` falls back
  to the resolved ``background_color`` when omitted.
- Layout: ``content_width``, ``content_padding``, ``card_padding``,
  ``content_radius``, ``block_spacing``, ``border_radius``,
  ``table_cell_padding`` and ``button_padding``.
- ``resources-origin``: optional base URL used to turn relative resource paths
  (images, fonts) into absolute URLs.

The defaults follow the white-minimal Theme v2 contract: white body and card,
dark text, teal accent, a 17px body size with 1.65 line height, a 30px h1 and a
10px box radius. Cards nested inside the outer wrapper use ``card_padding``
(24px) so their padding never doubles ``content_padding``. Headings render bold
by default. Unknown keys are ignored.
"""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit

DEFAULT_FONT_FAMILY = "Arial, sans-serif"
DEFAULT_FONT_SIZE = "17px"
DEFAULT_LINE_HEIGHT = "1.65"
DEFAULT_H1_SIZE = "30px"
DEFAULT_H2_SIZE = "24px"
DEFAULT_H3_SIZE = "20px"
DEFAULT_H4_SIZE = "18px"
DEFAULT_H5_SIZE = "17px"
DEFAULT_H6_SIZE = "17px"
DEFAULT_HEADING_LINE_HEIGHT = "1.25"
DEFAULT_BACKGROUND_COLOR = "#FFFFFF"
DEFAULT_SURFACE_COLOR = "#FFFFFF"
DEFAULT_TEXT_COLOR = "#111827"
DEFAULT_MUTED_COLOR = "#6B7280"
DEFAULT_HEADING_COLOR = "#111827"
DEFAULT_BORDER_COLOR = "#E5E7EB"
DEFAULT_ACCENT_COLOR = "#0F766E"
DEFAULT_BUTTON_TEXT_COLOR = "#FFFFFF"
DEFAULT_TABLE_HEADER_BACKGROUND = "#F9FAFB"
DEFAULT_QUOTE_BACKGROUND = "#F9FAFB"
DEFAULT_QUOTE_BORDER_COLOR = "#0F766E"
DEFAULT_CODE_BACKGROUND = "#F3F4F6"
DEFAULT_CONTENT_WIDTH = "600px"
DEFAULT_CONTENT_PADDING = "32px"
DEFAULT_CARD_PADDING = "24px"
DEFAULT_CONTENT_RADIUS = "12px"
DEFAULT_BLOCK_SPACING = "24px"
DEFAULT_BORDER_RADIUS = "10px"
DEFAULT_TABLE_CELL_PADDING = "12px 14px"
DEFAULT_BUTTON_PADDING = "14px 24px"


@dataclass(frozen=True)
class Theme:
    """
    Immutable email theme resolved from frontmatter or ``config``.

    Every field is already normalized: defaults are applied, numeric scalars
    become strings, and each heading font family falls back to
    :attr:`font_family`. :attr:`surface_color` falls back to the resolved
    :attr:`background_color` when omitted. Headings are bold unless a future
    contract exposes an override.

    Attributes:
        font_family: Base font stack for body copy and headings.
        h1_font_family: Font stack for level-one headings.
        h2_font_family: Font stack for level-two headings.
        h3_font_family: Font stack for level-three headings.
        h4_font_family: Font stack for level-four headings.
        h5_font_family: Font stack for level-five headings.
        h6_font_family: Font stack for level-six headings.
        font_size: Body font size.
        line_height: Body line height as a unitless multiplier.
        h1_size: Font size for level-one headings.
        h2_size: Font size for level-two headings.
        h3_size: Font size for level-three headings.
        h4_size: Font size for level-four headings.
        h5_size: Font size for level-five headings.
        h6_size: Font size for level-six headings.
        heading_line_height: Shared line height for headings.
        headings_bold: Whether headings render bold (default ``True``).
        background_color: Email body background color.
        surface_color: Content card background; defaults to the resolved
            :attr:`background_color` when omitted.
        text_color: Default body text color.
        muted_color: Secondary or de-emphasized text color.
        heading_color: Heading text color.
        border_color: Card, table and divider border color.
        accent_color: Accent color for links, buttons and quote accents.
        button_text_color: Button label color.
        table_header_background: Table header row background color.
        quote_background: Callout/blockquote background color.
        quote_border_color: Callout/blockquote left border color.
        code_background: Inline code and code-block background color.
        content_width: Maximum content width.
        content_padding: Inner padding of the outer content card and callouts.
        card_padding: Inner padding of a ``::: card`` section, kept below
            ``content_padding`` so a nested card does not double the gap.
        content_radius: Corner radius of the content card.
        block_spacing: Vertical rhythm between blocks and headings.
        border_radius: Corner radius for buttons, images and boxed elements.
        table_cell_padding: CSS padding shorthand for table cells.
        button_padding: CSS padding shorthand for buttons.
        resources_origin: Optional base URL for relative resource paths.

    """

    font_family: str = DEFAULT_FONT_FAMILY
    h1_font_family: str = DEFAULT_FONT_FAMILY
    h2_font_family: str = DEFAULT_FONT_FAMILY
    h3_font_family: str = DEFAULT_FONT_FAMILY
    h4_font_family: str = DEFAULT_FONT_FAMILY
    h5_font_family: str = DEFAULT_FONT_FAMILY
    h6_font_family: str = DEFAULT_FONT_FAMILY
    font_size: str = DEFAULT_FONT_SIZE
    line_height: str = DEFAULT_LINE_HEIGHT
    h1_size: str = DEFAULT_H1_SIZE
    h2_size: str = DEFAULT_H2_SIZE
    h3_size: str = DEFAULT_H3_SIZE
    h4_size: str = DEFAULT_H4_SIZE
    h5_size: str = DEFAULT_H5_SIZE
    h6_size: str = DEFAULT_H6_SIZE
    heading_line_height: str = DEFAULT_HEADING_LINE_HEIGHT
    headings_bold: bool = True
    background_color: str = DEFAULT_BACKGROUND_COLOR
    surface_color: str = DEFAULT_SURFACE_COLOR
    text_color: str = DEFAULT_TEXT_COLOR
    muted_color: str = DEFAULT_MUTED_COLOR
    heading_color: str = DEFAULT_HEADING_COLOR
    border_color: str = DEFAULT_BORDER_COLOR
    accent_color: str = DEFAULT_ACCENT_COLOR
    button_text_color: str = DEFAULT_BUTTON_TEXT_COLOR
    table_header_background: str = DEFAULT_TABLE_HEADER_BACKGROUND
    quote_background: str = DEFAULT_QUOTE_BACKGROUND
    quote_border_color: str = DEFAULT_QUOTE_BORDER_COLOR
    code_background: str = DEFAULT_CODE_BACKGROUND
    content_width: str = DEFAULT_CONTENT_WIDTH
    content_padding: str = DEFAULT_CONTENT_PADDING
    card_padding: str = DEFAULT_CARD_PADDING
    content_radius: str = DEFAULT_CONTENT_RADIUS
    block_spacing: str = DEFAULT_BLOCK_SPACING
    border_radius: str = DEFAULT_BORDER_RADIUS
    table_cell_padding: str = DEFAULT_TABLE_CELL_PADDING
    button_padding: str = DEFAULT_BUTTON_PADDING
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
