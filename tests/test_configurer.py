"""
Tests for the configurer: frontmatter parsing and theme resolution.

Covers the US-002 contract: YAML frontmatter becomes a resolved theme, defaults
are applied, heading fonts fall back to ``font_family``, ``resources-origin``
turns relative resource paths absolute, and malformed YAML never crashes.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError, asdict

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

    def test_resolve_theme_none_matches_theme_v2_token_map(self) -> None:
        """Every Theme v2 token resolves to its documented default."""
        expected = {
            "font_family": "Arial, sans-serif",
            "h1_font_family": "Arial, sans-serif",
            "h2_font_family": "Arial, sans-serif",
            "h3_font_family": "Arial, sans-serif",
            "h4_font_family": "Arial, sans-serif",
            "h5_font_family": "Arial, sans-serif",
            "h6_font_family": "Arial, sans-serif",
            "font_size": "17px",
            "line_height": "1.65",
            "h1_size": "30px",
            "h2_size": "24px",
            "h3_size": "20px",
            "h4_size": "18px",
            "h5_size": "17px",
            "h6_size": "17px",
            "heading_line_height": "1.25",
            "headings_bold": True,
            "background_color": "#FFFFFF",
            "surface_color": "#FFFFFF",
            "text_color": "#111827",
            "muted_color": "#6B7280",
            "heading_color": "#111827",
            "border_color": "#E5E7EB",
            "accent_color": "#0F766E",
            "button_text_color": "#FFFFFF",
            "table_header_background": "#F9FAFB",
            "quote_background": "#F9FAFB",
            "quote_border_color": "#0F766E",
            "code_background": "#F3F4F6",
            "content_width": "600px",
            "content_padding": "32px",
            "card_padding": "24px",
            "content_radius": "12px",
            "block_spacing": "24px",
            "border_radius": "10px",
            "table_cell_padding": "12px 14px",
            "button_padding": "14px 24px",
            "resources_origin": None,
        }

        theme = resolve_theme(None)

        assert asdict(theme) == expected


class TestResolveThemeTokens:
    """Tests for Theme v2 token overrides."""

    def test_resolve_theme_overrides_typography_tokens(self) -> None:
        """Typography tokens accept string and numeric overrides."""
        theme = resolve_theme(
            {
                "font_size": "18px",
                "line_height": 1.8,
                "h1_size": "40px",
                "h2_size": "28px",
                "h3_size": "22px",
                "h4_size": "20px",
                "h5_size": "18px",
                "h6_size": "17px",
                "heading_line_height": "1.3",
            }
        )

        assert theme.font_size == "18px"
        assert theme.line_height == "1.8"
        assert theme.h1_size == "40px"
        assert theme.h2_size == "28px"
        assert theme.h3_size == "22px"
        assert theme.h4_size == "20px"
        assert theme.h5_size == "18px"
        assert theme.h6_size == "17px"
        assert theme.heading_line_height == "1.3"

    def test_resolve_theme_overrides_color_tokens(self) -> None:
        """Color tokens are preserved verbatim from the config mapping."""
        theme = resolve_theme(
            {
                "background_color": "#101010",
                "surface_color": "#202020",
                "text_color": "#303030",
                "muted_color": "#404040",
                "heading_color": "#505050",
                "border_color": "#606060",
                "accent_color": "#707070",
                "button_text_color": "#808080",
                "table_header_background": "#909090",
                "quote_background": "#A0A0A0",
                "quote_border_color": "#B0B0B0",
                "code_background": "#C0C0C0",
            }
        )

        assert theme.background_color == "#101010"
        assert theme.surface_color == "#202020"
        assert theme.text_color == "#303030"
        assert theme.muted_color == "#404040"
        assert theme.heading_color == "#505050"
        assert theme.border_color == "#606060"
        assert theme.accent_color == "#707070"
        assert theme.button_text_color == "#808080"
        assert theme.table_header_background == "#909090"
        assert theme.quote_background == "#A0A0A0"
        assert theme.quote_border_color == "#B0B0B0"
        assert theme.code_background == "#C0C0C0"

    def test_resolve_theme_overrides_layout_tokens(self) -> None:
        """Layout tokens accept string and numeric overrides."""
        theme = resolve_theme(
            {
                "content_width": 720,
                "content_padding": "24px",
                "card_padding": "18px",
                "content_radius": "8px",
                "block_spacing": "16px",
                "border_radius": "6px",
                "table_cell_padding": "8px 10px",
                "button_padding": "12px 20px",
            }
        )

        assert theme.content_width == "720"
        assert theme.content_padding == "24px"
        assert theme.card_padding == "18px"
        assert theme.content_radius == "8px"
        assert theme.block_spacing == "16px"
        assert theme.border_radius == "6px"
        assert theme.table_cell_padding == "8px 10px"
        assert theme.button_padding == "12px 20px"

    def test_resolve_theme_ignores_unknown_keys(self) -> None:
        """Unknown frontmatter keys do not reach the resolved theme."""
        theme = resolve_theme({"unknown_token": "ignored", "theme": {"a": 1}})

        assert asdict(theme) == asdict(resolve_theme(None))


class TestResolveThemeSurfaceFallback:
    """Tests for the ``surface_color`` -> ``background_color`` fallback."""

    def test_resolve_theme_surface_color_falls_back_to_background(self) -> None:
        """An overridden background also drives the omitted surface color."""
        theme = resolve_theme({"background_color": "#101010"})

        assert theme.surface_color == "#101010"

    def test_resolve_theme_explicit_surface_color_wins(self) -> None:
        """An explicit surface color wins over the background fallback."""
        theme = resolve_theme(
            {"background_color": "#101010", "surface_color": "#202020"}
        )

        assert theme.surface_color == "#202020"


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
