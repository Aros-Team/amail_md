"""
Tests for theme configuration and warnings in ``markdown_to_email``.

Covers the US-002 contract: frontmatter resolves into ``meta``, the ``config``
argument is honored (and overridden by frontmatter unless ``config_override`` is
set), linter findings are collected in ``warnings``, theme values reach the
rendered HTML, and ``resources-origin`` turns relative image paths absolute.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

from amail_md import markdown_to_email


class TestMetaResolution:
    """Tests for the resolved configuration exposed through ``meta``."""

    def test_markdown_to_email_frontmatter_populates_meta(self) -> None:
        """Frontmatter theme keys are resolved into ``meta`` with defaults."""
        source = (
            "---\n"
            'font_family: "Georgia, serif"\n'
            'h2_font_family: "Times, serif"\n'
            'background_color: "#101010"\n'
            "content_width: 640\n"
            "---\n"
            "# Title"
        )

        result = markdown_to_email(source)

        meta = result["meta"]
        assert meta["font_family"] == "Georgia, serif"
        assert meta["h1_font_family"] == "Georgia, serif"
        assert meta["h2_font_family"] == "Times, serif"
        assert meta["h3_font_family"] == "Georgia, serif"
        assert meta["background_color"] == "#101010"
        assert meta["content_width"] == "640"
        assert meta["headings_bold"] is True

    def test_markdown_to_email_meta_excludes_send_metadata(self) -> None:
        """Frontmatter is theme config; send metadata never reaches ``meta``."""
        source = (
            "---\n"
            "subject: Welcome\n"
            "preheader: Hello\n"
            'font_family: "Georgia, serif"\n'
            "---\n"
            "# Title"
        )

        result = markdown_to_email(source)

        assert result["meta"]["font_family"] == "Georgia, serif"
        assert "subject" not in result["meta"]
        assert "preheader" not in result["meta"]

    def test_markdown_to_email_uses_config_when_no_frontmatter(self) -> None:
        """Without frontmatter the ``config`` argument feeds the theme."""
        result = markdown_to_email(
            "# Title", config={"font_family": "Courier New", "text_color": "#222222"}
        )

        assert result["meta"]["font_family"] == "Courier New"
        assert result["meta"]["text_color"] == "#222222"

    def test_markdown_to_email_without_config_uses_defaults(self) -> None:
        """No frontmatter and no config resolves every documented default."""
        result = markdown_to_email("# Title")

        assert result["meta"]["font_family"] == "Arial, sans-serif"
        assert result["meta"]["background_color"] == "#FFFFFF"
        assert result["meta"]["content_width"] == "600px"

    def test_markdown_to_email_meta_contains_theme_v2_tokens(self) -> None:
        """``meta`` exposes every resolved Theme v2 token with its default."""
        result = markdown_to_email("# Title")

        meta = result["meta"]
        assert meta["surface_color"] == "#FFFFFF"
        assert meta["text_color"] == "#111827"
        assert meta["muted_color"] == "#6B7280"
        assert meta["heading_color"] == "#111827"
        assert meta["border_color"] == "#E5E7EB"
        assert meta["accent_color"] == "#0F766E"
        assert meta["button_text_color"] == "#FFFFFF"
        assert meta["table_header_background"] == "#F9FAFB"
        assert meta["quote_background"] == "#F9FAFB"
        assert meta["quote_border_color"] == "#0F766E"
        assert meta["code_background"] == "#F3F4F6"
        assert meta["font_size"] == "17px"
        assert meta["line_height"] == "1.65"
        assert meta["h1_size"] == "30px"
        assert meta["h2_size"] == "24px"
        assert meta["h3_size"] == "20px"
        assert meta["h4_size"] == "18px"
        assert meta["h5_size"] == "17px"
        assert meta["h6_size"] == "17px"
        assert meta["heading_line_height"] == "1.25"
        assert meta["content_padding"] == "32px"
        assert meta["card_padding"] == "24px"
        assert meta["content_radius"] == "12px"
        assert meta["block_spacing"] == "24px"
        assert meta["border_radius"] == "10px"
        assert meta["table_cell_padding"] == "12px 14px"
        assert meta["button_padding"] == "14px 24px"

    def test_markdown_to_email_surface_color_falls_back_to_background(self) -> None:
        """Frontmatter that only overrides the background drives the surface."""
        source = '---\nbackground_color: "#101010"\n---\n# Title'

        result = markdown_to_email(source)

        assert result["meta"]["background_color"] == "#101010"
        assert result["meta"]["surface_color"] == "#101010"

    def test_markdown_to_email_explicit_surface_color_wins(self) -> None:
        """Frontmatter surface color wins over the background fallback."""
        source = (
            "---\n"
            'background_color: "#101010"\n'
            'surface_color: "#202020"\n'
            "---\n"
            "# Title"
        )

        result = markdown_to_email(source)

        assert result["meta"]["background_color"] == "#101010"
        assert result["meta"]["surface_color"] == "#202020"

    def test_markdown_to_email_ignores_unknown_theme_keys(self) -> None:
        """Unknown frontmatter keys are ignored instead of reaching ``meta``."""
        source = "---\nunknown_token: ignored\n---\n# Title"

        result = markdown_to_email(source)

        assert "unknown_token" not in result["meta"]
        assert result["meta"]["accent_color"] == "#0F766E"


class TestConfigOverride:
    """Tests for the frontmatter vs ``config`` precedence rules."""

    def test_markdown_to_email_ignores_config_when_frontmatter_present(self) -> None:
        """By default an existing frontmatter block wins over ``config``."""
        source = '---\nfont_family: "Georgia, serif"\n---\n# Title'

        result = markdown_to_email(source, config={"font_family": "Courier New"})

        assert result["meta"]["font_family"] == "Georgia, serif"

    def test_markdown_to_email_config_override_replaces_frontmatter(self) -> None:
        """``config_override=True`` replaces the frontmatter theme."""
        source = '---\nfont_family: "Georgia, serif"\n---\n# Title'

        result = markdown_to_email(
            source,
            config={"font_family": "Courier New"},
            config_override=True,
        )

        assert result["meta"]["font_family"] == "Courier New"

    def test_markdown_to_email_config_override_with_none_resets_to_defaults(
        self,
    ) -> None:
        """Overriding with no config drops the frontmatter theme entirely."""
        source = '---\nfont_family: "Georgia, serif"\n---\n# Title'

        result = markdown_to_email(source, config_override=True)

        assert result["meta"]["font_family"] == "Arial, sans-serif"


class TestWarnings:
    """Tests for collecting linter findings in ``result['warnings']``."""

    def test_markdown_to_email_collects_linter_warnings(self) -> None:
        """Relative URLs and missing alt text are returned as warnings."""
        source = "[Docs](/docs)\n\n![](images/logo.png)"

        result = markdown_to_email(source)

        codes = {warning.code for warning in result["warnings"]}
        assert codes == {
            "LINK_RELATIVE_URL",
            "IMAGE_RELATIVE_URL",
            "IMAGE_MISSING_ALT",
        }

    def test_markdown_to_email_maps_warning_to_source_line(self) -> None:
        """A finding after frontmatter maps back to its original source line."""
        source = '---\nfont_family: "Georgia, serif"\n---\n[Bad](/relative)'

        result = markdown_to_email(source)

        assert len(result["warnings"]) == 1
        warning = result["warnings"][0]
        assert warning.code == "LINK_RELATIVE_URL"
        assert warning.line == 4

    def test_markdown_to_email_returns_no_warnings_for_valid_source(self) -> None:
        """Absolute URLs and alt text produce an empty warning list."""
        source = "![Logo](https://example.com/logo.png)"

        result = markdown_to_email(source)

        assert result["warnings"] == []
        assert result["meta"]["font_family"] == "Arial, sans-serif"


class TestThemeRendering:
    """Tests that the resolved theme reaches the compiled HTML."""

    def test_markdown_to_email_applies_theme_to_html(self) -> None:
        """Background, text, font, radius, width and bold headings reach HTML."""
        source = (
            "---\n"
            'font_family: "Georgia, serif"\n'
            'h2_font_family: "Times, serif"\n'
            'background_color: "#f0f0f0"\n'
            'text_color: "#333333"\n'
            'accent_color: "#ff0000"\n'
            'border_radius: "12px"\n'
            'content_width: "640px"\n'
            "---\n"
            "# Title\n\n"
            "## Section\n\n"
            "![Logo](https://example.com/logo.png)\n\n"
            "[Go](https://example.com){.button}"
        )

        result = markdown_to_email(source)

        html = result["html"]
        assert "background-color:#f0f0f0" in html
        assert "color:#333333" in html
        assert "font-family:Georgia, serif" in html
        assert "border-radius:12px" in html
        assert "max-width:640px" in html
        assert 'bgcolor="#ff0000"' in html
        assert "h1, h2, h3, h4, h5, h6 { font-weight: bold; }" in html
        assert "h2 { font-family: Times, serif; }" in html


class TestResourcesOrigin:
    """Tests for resolving relative resource paths through ``resources-origin``."""

    def test_markdown_to_email_resolves_relative_image_src(self) -> None:
        """A relative image src is joined to the configured origin in HTML."""
        source = (
            "---\n"
            "resources-origin: https://cdn.example.com/assets\n"
            "---\n"
            "![Logo](images/logo.png)"
        )

        result = markdown_to_email(source)

        assert 'src="https://cdn.example.com/assets/images/logo.png"' in result["html"]
        assert 'src="images/logo.png"' not in result["html"]

    def test_markdown_to_email_preserves_absolute_image_src(self) -> None:
        """Absolute image URLs are never rewritten by ``resources-origin``."""
        source = (
            "---\n"
            "resources-origin: https://cdn.example.com/assets\n"
            "---\n"
            "![Logo](https://other.example.com/logo.png)"
        )

        result = markdown_to_email(source)

        assert 'src="https://other.example.com/logo.png"' in result["html"]
        assert "cdn.example.com" not in result["html"]

    def test_markdown_to_email_without_origin_keeps_relative_image_src(self) -> None:
        """Without an origin the image src is emitted unchanged."""
        result = markdown_to_email("![Logo](images/logo.png)")

        assert 'src="images/logo.png"' in result["html"]
        assert result["meta"]["resources_origin"] is None
