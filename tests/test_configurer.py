"""
Tests for the configurer: frontmatter parsing and theme resolution.

Covers the US-002 contract: YAML frontmatter becomes a resolved theme, defaults
are applied, heading fonts fall back to ``font_family``, ``resources-origin``
turns relative resource paths absolute, and malformed YAML never crashes.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from amail_md.core.models.theme import (
    DEFAULT_ACCENT_COLOR,
    DEFAULT_BACKGROUND_COLOR,
    DEFAULT_BORDER_RADIUS,
    DEFAULT_CONTENT_WIDTH,
    DEFAULT_FONT_FAMILY,
    DEFAULT_TEXT_COLOR,
    Theme,
)
from amail_md.core.services.configurer.engine import (
    parse_frontmatter,
    resolve_theme,
)


class TestParseFrontmatter:
    """Tests for extracting the leading YAML block."""

    def test_parse_frontmatter_returns_body_offset_and_config(self) -> None:
        """A closed block is removed and its YAML becomes the config mapping."""
        source = "---\nfont_family: Georgia\n---\n# Hello"

        parsed = parse_frontmatter(source)

        assert parsed.body == "# Hello"
        assert parsed.line_offset == 3
        assert parsed.config == {"font_family": "Georgia"}
        assert parsed.warnings == ()

    def test_parse_frontmatter_absent_returns_source_unchanged(self) -> None:
        """Source without a block is returned intact with an empty config."""
        source = "# Hello\n\nBody text."

        parsed = parse_frontmatter(source)

        assert parsed.body == source
        assert parsed.line_offset == 0
        assert parsed.config is None
        assert parsed.warnings == ()

    def test_parse_frontmatter_unclosed_returns_source_unchanged(self) -> None:
        """A block without a closing fence is not treated as frontmatter."""
        source = "---\nfont_family: Georgia\n# Not closed"

        parsed = parse_frontmatter(source)

        assert parsed.body == source
        assert parsed.line_offset == 0
        assert parsed.config is None

    def test_parse_frontmatter_empty_block_returns_none_config(self) -> None:
        """An empty block is removed but yields no config and no warning."""
        source = "---\n---\nBody"

        parsed = parse_frontmatter(source)

        assert parsed.body == "Body"
        assert parsed.line_offset == 2
        assert parsed.config is None
        assert parsed.warnings == ()

    def test_parse_frontmatter_invalid_yaml_returns_none_and_warning(self) -> None:
        """Malformed YAML does not raise; it yields a config-less warning."""
        source = "---\nfont_family: [unclosed\n---\nBody"

        parsed = parse_frontmatter(source)

        assert parsed.body == "Body"
        assert parsed.line_offset == 3
        assert parsed.config is None
        assert len(parsed.warnings) == 1
        assert parsed.warnings[0].startswith("Invalid YAML frontmatter:")

    def test_parse_frontmatter_non_mapping_returns_none_and_warning(self) -> None:
        """A YAML sequence is not a valid config mapping and is reported."""
        source = "---\n- one\n- two\n---\nBody"

        parsed = parse_frontmatter(source)

        assert parsed.config is None
        assert parsed.warnings == ("Frontmatter must be a YAML mapping.",)

    def test_parse_frontmatter_resolves_into_theme(self) -> None:
        """Parsed frontmatter feeds directly into a resolved theme."""
        source = (
            "---\n"
            "font_family: Georgia\n"
            'background_color: "#000000"\n'
            "resources-origin: https://cdn.example.com/assets\n"
            "---\n"
            "# Hello"
        )

        parsed = parse_frontmatter(source)
        theme = resolve_theme(parsed.config)

        assert parsed.body == "# Hello"
        assert theme.font_family == "Georgia"
        assert theme.background_color == "#000000"
        assert theme.resources_origin == "https://cdn.example.com/assets"


class TestResolveThemeDefaults:
    """Tests for documented defaults."""

    def test_resolve_theme_none_applies_defaults(self) -> None:
        """No config produces every documented default."""
        theme = resolve_theme(None)

        assert theme.font_family == DEFAULT_FONT_FAMILY
        assert theme.h1_font_family == DEFAULT_FONT_FAMILY
        assert theme.h2_font_family == DEFAULT_FONT_FAMILY
        assert theme.h3_font_family == DEFAULT_FONT_FAMILY
        assert theme.h4_font_family == DEFAULT_FONT_FAMILY
        assert theme.h5_font_family == DEFAULT_FONT_FAMILY
        assert theme.h6_font_family == DEFAULT_FONT_FAMILY
        assert theme.background_color == DEFAULT_BACKGROUND_COLOR
        assert theme.text_color == DEFAULT_TEXT_COLOR
        assert theme.accent_color == DEFAULT_ACCENT_COLOR
        assert theme.border_radius == DEFAULT_BORDER_RADIUS
        assert theme.content_width == DEFAULT_CONTENT_WIDTH
        assert theme.headings_bold is True
        assert theme.resources_origin is None

    def test_resolve_theme_normalizes_scalar_values_to_strings(self) -> None:
        """Non-string scalars such as an integer width become strings."""
        theme = resolve_theme({"content_width": 640})

        assert theme.content_width == "640"


class TestResolveThemeFonts:
    """Tests for heading font overrides and fallback."""

    def test_resolve_theme_heading_fonts_fall_back_to_font_family(self) -> None:
        """One base font family drives every heading when no override exists."""
        theme = resolve_theme({"font_family": "Georgia, serif"})

        assert theme.font_family == "Georgia, serif"
        assert theme.h1_font_family == "Georgia, serif"
        assert theme.h2_font_family == "Georgia, serif"
        assert theme.h3_font_family == "Georgia, serif"
        assert theme.h4_font_family == "Georgia, serif"
        assert theme.h5_font_family == "Georgia, serif"
        assert theme.h6_font_family == "Georgia, serif"

    def test_resolve_theme_heading_font_overrides_font_family(self) -> None:
        """A per-level font family overrides the base without leaking levels."""
        theme = resolve_theme(
            {"font_family": "Georgia, serif", "h2_font_family": "Times, serif"}
        )

        assert theme.h1_font_family == "Georgia, serif"
        assert theme.h2_font_family == "Times, serif"
        assert theme.h3_font_family == "Georgia, serif"


class TestThemeResolveResource:
    """Tests for ``resources-origin`` resolution of resource paths."""

    def test_theme_resolve_resource_joins_relative_image_path(self) -> None:
        """A relative image path is joined to the configured origin."""
        theme = resolve_theme({"resources-origin": "https://cdn.example.com/assets"})

        resolved = theme.resolve_resource("images/logo.png")

        assert resolved == "https://cdn.example.com/assets/images/logo.png"

    def test_theme_resolve_resource_joins_relative_font_path(self) -> None:
        """A relative font path is joined to the configured origin."""
        theme = resolve_theme({"resources-origin": "https://cdn.example.com/assets/"})

        resolved = theme.resolve_resource("fonts/worksans.woff2")

        assert resolved == "https://cdn.example.com/assets/fonts/worksans.woff2"

    def test_theme_resolve_resource_preserves_absolute_url(self) -> None:
        """An absolute URL is never rewritten."""
        theme = resolve_theme({"resources-origin": "https://cdn.example.com/assets"})

        resolved = theme.resolve_resource("https://other.example.com/logo.png")

        assert resolved == "https://other.example.com/logo.png"

    def test_theme_resolve_resource_preserves_protocol_relative_url(self) -> None:
        """A protocol-relative URL is treated as absolute."""
        theme = resolve_theme({"resources-origin": "https://cdn.example.com/assets"})

        resolved = theme.resolve_resource("//cdn.example.com/logo.png")

        assert resolved == "//cdn.example.com/logo.png"

    def test_theme_resolve_resource_without_origin_returns_path(self) -> None:
        """Without an origin a relative path is left unchanged."""
        theme = resolve_theme(None)

        resolved = theme.resolve_resource("images/logo.png")

        assert resolved == "images/logo.png"


class TestThemeModel:
    """Tests for the immutable theme model."""

    def test_theme_is_frozen(self) -> None:
        """Resolved themes cannot be mutated after construction."""
        theme = resolve_theme(None)

        assert isinstance(theme, Theme)
        with pytest.raises(FrozenInstanceError):
            theme.font_family = "Other"  # type: ignore[misc]
