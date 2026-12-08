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
Configurer engine: YAML frontmatter parsing and theme resolution.

Pure functions only. ``parse_frontmatter`` extracts a leading YAML block from
markdown source without raising on malformed input. ``resolve_theme``
normalizes a raw mapping into an immutable
:class:`~amail_md.core.models.theme.Theme`, applying the Theme v2 defaults,
heading-font fallbacks and the ``surface_color`` -> ``background_color``
fallback.

Frontmatter is render/theme configuration only; send metadata such as
``subject``, ``preheader``, recipients, or headers is not part of this contract.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import yaml

from amail_md.core.models.theme import (
    DEFAULT_ACCENT_COLOR,
    DEFAULT_BACKGROUND_COLOR,
    DEFAULT_BLOCK_SPACING,
    DEFAULT_BORDER_COLOR,
    DEFAULT_BORDER_RADIUS,
    DEFAULT_BUTTON_PADDING,
    DEFAULT_BUTTON_TEXT_COLOR,
    DEFAULT_CARD_PADDING,
    DEFAULT_CODE_BACKGROUND,
    DEFAULT_CONTENT_PADDING,
    DEFAULT_CONTENT_RADIUS,
    DEFAULT_CONTENT_WIDTH,
    DEFAULT_FONT_FAMILY,
    DEFAULT_FONT_SIZE,
    DEFAULT_H1_SIZE,
    DEFAULT_H2_SIZE,
    DEFAULT_H3_SIZE,
    DEFAULT_H4_SIZE,
    DEFAULT_H5_SIZE,
    DEFAULT_H6_SIZE,
    DEFAULT_HEADING_COLOR,
    DEFAULT_HEADING_LINE_HEIGHT,
    DEFAULT_LINE_HEIGHT,
    DEFAULT_MUTED_COLOR,
    DEFAULT_QUOTE_BACKGROUND,
    DEFAULT_QUOTE_BORDER_COLOR,
    DEFAULT_TABLE_CELL_PADDING,
    DEFAULT_TABLE_HEADER_BACKGROUND,
    DEFAULT_TEXT_COLOR,
    Theme,
)

_HEADING_LEVELS = range(1, 7)


@dataclass(frozen=True)
class Frontmatter:
    """
    Result of parsing a leading YAML frontmatter block.

    Attributes:
        body: Markdown body with the frontmatter block removed. When no block
            is present, this is the original source.
        line_offset: Number of source lines occupied by the block, so body
            line 1 maps to source line ``line_offset + 1``.
        config: Parsed YAML mapping, or ``None`` when the block is absent,
            empty, malformed, or not a mapping.
        warnings: Human-readable warnings produced while parsing. Empty when
            the block is absent or parsed cleanly.

    """

    body: str
    line_offset: int
    config: dict[str, Any] | None = None
    warnings: tuple[str, ...] = ()


def parse_frontmatter(source: str) -> Frontmatter:
    """
    Parse a leading YAML frontmatter block from markdown source.

    A block is recognized only when the first line is ``---`` and a later line
    is also ``---``. The text between is parsed with ``yaml.safe_load`` and must
    produce a mapping. Malformed YAML, an empty block, an unclosed block, or a
    non-mapping value yields ``config=None`` (plus a warning for the malformed
    and non-mapping cases) instead of raising.

    Args:
        source: Markdown source that may begin with a ``---`` line.

    Returns:
        A :class:`Frontmatter` carrying the body, line offset, parsed config,
        and any warnings.

    """
    lines = source.splitlines()
    if not lines or lines[0].strip() != "---":
        return Frontmatter(body=source, line_offset=0)

    closing = next(
        (index for index in range(1, len(lines)) if lines[index].strip() == "---"),
        None,
    )
    if closing is None:
        return Frontmatter(body=source, line_offset=0)

    raw = "\n".join(lines[1:closing])
    body = "\n".join(lines[closing + 1 :])
    offset = closing + 1

    try:
        loaded = yaml.safe_load(raw) if raw.strip() else None
    except yaml.YAMLError as exc:
        return Frontmatter(
            body=body,
            line_offset=offset,
            warnings=(f"Invalid YAML frontmatter: {exc}",),
        )

    if loaded is None:
        return Frontmatter(body=body, line_offset=offset)

    if not isinstance(loaded, dict):
        return Frontmatter(
            body=body,
            line_offset=offset,
            warnings=("Frontmatter must be a YAML mapping.",),
        )

    config = {str(key): value for key, value in loaded.items()}
    return Frontmatter(body=body, line_offset=offset, config=config)


def resolve_theme(config: Mapping[str, Any] | None) -> Theme:
    """
    Resolve a raw frontmatter/config mapping into a :class:`Theme`.

    Missing keys take the documented Theme v2 defaults. Each
    ``hN_font_family`` falls back to ``font_family`` when omitted, so one base
    font drives every heading, and ``surface_color`` falls back to the resolved
    ``background_color``. Scalar values (for example an integer ``content_width``
    or a float ``line_height``) are normalized to strings. Unknown keys are
    ignored. Headings are bold by default.

    Args:
        config: Raw mapping from frontmatter or the public ``config`` argument.

    Returns:
        A fully populated, immutable :class:`Theme`.

    """
    raw = config or {}
    font_family = _text(raw.get("font_family"), DEFAULT_FONT_FAMILY)
    heading_fonts = {
        level: _text(raw.get(f"h{level}_font_family"), font_family)
        for level in _HEADING_LEVELS
    }
    background_color = _text(raw.get("background_color"), DEFAULT_BACKGROUND_COLOR)
    surface_color = _text(raw.get("surface_color"), background_color)

    return Theme(
        font_family=font_family,
        h1_font_family=heading_fonts[1],
        h2_font_family=heading_fonts[2],
        h3_font_family=heading_fonts[3],
        h4_font_family=heading_fonts[4],
        h5_font_family=heading_fonts[5],
        h6_font_family=heading_fonts[6],
        font_size=_text(raw.get("font_size"), DEFAULT_FONT_SIZE),
        line_height=_text(raw.get("line_height"), DEFAULT_LINE_HEIGHT),
        h1_size=_text(raw.get("h1_size"), DEFAULT_H1_SIZE),
        h2_size=_text(raw.get("h2_size"), DEFAULT_H2_SIZE),
        h3_size=_text(raw.get("h3_size"), DEFAULT_H3_SIZE),
        h4_size=_text(raw.get("h4_size"), DEFAULT_H4_SIZE),
        h5_size=_text(raw.get("h5_size"), DEFAULT_H5_SIZE),
        h6_size=_text(raw.get("h6_size"), DEFAULT_H6_SIZE),
        heading_line_height=_text(
            raw.get("heading_line_height"), DEFAULT_HEADING_LINE_HEIGHT
        ),
        background_color=background_color,
        surface_color=surface_color,
        text_color=_text(raw.get("text_color"), DEFAULT_TEXT_COLOR),
        muted_color=_text(raw.get("muted_color"), DEFAULT_MUTED_COLOR),
        heading_color=_text(raw.get("heading_color"), DEFAULT_HEADING_COLOR),
        border_color=_text(raw.get("border_color"), DEFAULT_BORDER_COLOR),
        accent_color=_text(raw.get("accent_color"), DEFAULT_ACCENT_COLOR),
        button_text_color=_text(
            raw.get("button_text_color"), DEFAULT_BUTTON_TEXT_COLOR
        ),
        table_header_background=_text(
            raw.get("table_header_background"), DEFAULT_TABLE_HEADER_BACKGROUND
        ),
        quote_background=_text(raw.get("quote_background"), DEFAULT_QUOTE_BACKGROUND),
        quote_border_color=_text(
            raw.get("quote_border_color"), DEFAULT_QUOTE_BORDER_COLOR
        ),
        code_background=_text(raw.get("code_background"), DEFAULT_CODE_BACKGROUND),
        content_width=_text(raw.get("content_width"), DEFAULT_CONTENT_WIDTH),
        content_padding=_text(raw.get("content_padding"), DEFAULT_CONTENT_PADDING),
        card_padding=_text(raw.get("card_padding"), DEFAULT_CARD_PADDING),
        content_radius=_text(raw.get("content_radius"), DEFAULT_CONTENT_RADIUS),
        block_spacing=_text(raw.get("block_spacing"), DEFAULT_BLOCK_SPACING),
        border_radius=_text(raw.get("border_radius"), DEFAULT_BORDER_RADIUS),
        table_cell_padding=_text(
            raw.get("table_cell_padding"), DEFAULT_TABLE_CELL_PADDING
        ),
        button_padding=_text(raw.get("button_padding"), DEFAULT_BUTTON_PADDING),
        resources_origin=_optional_text(raw.get("resources-origin")),
    )


def _text(value: object, default: str) -> str:
    """Return a normalized string value or the default when missing."""
    if value is None:
        return default
    return value if isinstance(value, str) else str(value)


def _optional_text(value: object) -> str | None:
    """Return a non-empty string value or ``None`` when missing or empty."""
    if value is None:
        return None
    text = value if isinstance(value, str) else str(value)
    return text or None
