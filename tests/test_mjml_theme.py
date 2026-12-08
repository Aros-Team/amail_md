"""
Tests for Theme v2 rendering through the MJML compiler.

Covers the white-minimal output contract from ``docs/planning/contracts.md``:

- the content card wrapper carries the surface background, border, radius and
  padding;
- the global typography comes from ``mj-all`` and the heading scale;
- tables, quotes, buttons, dividers, images and code use their theme tokens;
- a custom theme overrides every default;
- sequential and nested builds do not leak theme state;
- ``compile_mjml`` emits the card wrapper without touching the parser.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

from amail_md.core.models.email_structure.button import Button
from amail_md.core.models.email_structure.code import Code
from amail_md.core.models.email_structure.divider import Divider
from amail_md.core.models.email_structure.heading import Heading
from amail_md.core.models.email_structure.image import Image
from amail_md.core.models.email_structure.paragraph import Paragraph
from amail_md.core.models.email_structure.quote import Quote
from amail_md.core.models.email_structure.table import Table
from amail_md.core.models.theme import Theme
from amail_md.infrastructure.adapters.mjml.compiler import build_mjml, compile_mjml
from amail_md.infrastructure.adapters.mjml.theme_context import (
    current_theme,
    use_theme,
)


def _elements() -> list[object]:
    """Return one instance of every themed element, in rendering order."""
    return [
        Heading(level=1, text="Title"),
        Paragraph(text="Body copy"),
        Table(headers=["Name", "Score"], rows=[["Ana", "10"]], alignment=["left"]),
        Quote(text="A callout"),
        Button(href="https://example.com", text="Go"),
        Divider(),
        Image(src="https://example.com/photo.png", alt="Photo"),
        Code(code="x = 1"),
    ]


CUSTOM_THEME = Theme(
    font_family="Georgia, serif",
    font_size="18px",
    line_height="1.5",
    h1_size="40px",
    heading_line_height="1.1",
    background_color="#101010",
    surface_color="#202020",
    text_color="#EEEEEE",
    heading_color="#F5F5F5",
    border_color="#333333",
    accent_color="#FF0000",
    button_text_color="#000000",
    table_header_background="#444444",
    quote_background="#555555",
    quote_border_color="#66FF00",
    code_background="#222222",
    content_padding="8px",
    content_radius="4px",
    block_spacing="12px",
    border_radius="3px",
    table_cell_padding="4px 6px",
    button_padding="10px 20px",
)


class TestDefaultThemeRendering:
    """The documented white-minimal defaults reach the MJML document."""

    def test_build_mjml_contains_content_card_wrapper(self) -> None:
        """The whole body is wrapped in one themed content card."""
        mjml = build_mjml(_elements())

        assert (
            '<mj-wrapper background-color="#FFFFFF" '
            'border="1px solid #E5E7EB" border-radius="12px" padding="32px">'
        ) in mjml
        assert "</mj-wrapper>" in mjml

    def test_build_mjml_sets_global_typography(self) -> None:
        """mj-all carries the 17px/1.65 body scale and dark text."""
        mjml = build_mjml(_elements())

        assert (
            '<mj-all font-family="Arial, sans-serif" font-size="17px" '
            'line-height="1.65" color="#111827" />'
        ) in mjml

    def test_build_mjml_applies_heading_scale(self) -> None:
        """H1 uses the 30px scale, heading color, line height and rhythm."""
        mjml = build_mjml(_elements())

        assert (
            '<mj-text color="#111827" font-family="Arial, sans-serif" '
            'font-size="30px" font-weight="bold" line-height="1.25" '
            'padding="0 0 24px 0"><h1>Title</h1></mj-text>'
        ) in mjml

    def test_build_mjml_styles_table(self) -> None:
        """Table headers and cells use the header background, padding and border."""
        mjml = build_mjml(_elements())

        assert "background:#F9FAFB" in mjml
        assert "padding:12px 14px" in mjml
        assert "border:1px solid #E5E7EB" in mjml
        assert "font-weight:600" in mjml

    def test_build_mjml_styles_quote_as_callout(self) -> None:
        """Blockquotes become a callout with background and left border."""
        mjml = build_mjml(_elements())

        assert "background:#F9FAFB" in mjml
        assert "border-left:4px solid #0F766E" in mjml

    def test_build_mjml_styles_button(self) -> None:
        """Buttons use the accent background, label color and padding."""
        mjml = build_mjml(_elements())

        assert (
            '<mj-button background-color="#0F766E" color="#FFFFFF" '
            'href="https://example.com" inner-padding="14px 24px" '
            'border-radius="10px" font-size="17px" font-weight="600">'
            "Go</mj-button>"
        ) in mjml

    def test_build_mjml_styles_divider(self) -> None:
        """Dividers use the border color at 1px with vertical rhythm."""
        mjml = build_mjml(_elements())

        assert (
            '<mj-divider border-color="#E5E7EB" border-width="1px" '
            'padding="0 0 24px" />'
        ) in mjml

    def test_build_mjml_styles_image_radius(self) -> None:
        """Images use the theme corner radius."""
        mjml = build_mjml(_elements())

        assert 'border-radius="10px"' in mjml

    def test_build_mjml_styles_code_block(self) -> None:
        """Code blocks use the code background, padding and radius."""
        mjml = build_mjml(_elements())

        assert '<mj-text container-background-color="#F3F4F6"' in mjml
        assert "<pre><code>x = 1</code></pre>" in mjml

    def test_build_mjml_styles_links(self) -> None:
        """The head stylesheet colors links with the accent token."""
        mjml = build_mjml(_elements())

        assert "a { color: #0F766E; }" in mjml


class TestCustomThemeRendering:
    """A custom theme overrides every white-minimal default."""

    def test_build_mjml_overrides_card_wrapper(self) -> None:
        """Surface, border, radius, padding and body background are themed."""
        mjml = build_mjml(_elements(), CUSTOM_THEME)

        assert (
            '<mj-wrapper background-color="#202020" '
            'border="1px solid #333333" border-radius="4px" padding="8px">'
        ) in mjml
        assert 'background-color="#101010" width="600px"' in mjml

    def test_build_mjml_overrides_typography(self) -> None:
        """The global scale and heading size follow the custom tokens."""
        mjml = build_mjml(_elements(), CUSTOM_THEME)

        assert (
            '<mj-all font-family="Georgia, serif" font-size="18px" '
            'line-height="1.5" color="#EEEEEE" />'
        ) in mjml
        assert 'font-size="40px"' in mjml
        assert 'line-height="1.1"' in mjml
        assert 'color="#F5F5F5"' in mjml

    def test_build_mjml_overrides_components(self) -> None:
        """Table, quote, button, divider, image and code tokens are themed."""
        mjml = build_mjml(_elements(), CUSTOM_THEME)

        assert "background:#444444" in mjml
        assert "background:#555555" in mjml
        assert "border-left:4px solid #66FF00" in mjml
        assert 'background-color="#FF0000"' in mjml
        assert 'color="#000000"' in mjml
        assert 'inner-padding="10px 20px"' in mjml
        assert 'border-radius="3px"' in mjml
        assert 'border-color="#333333"' in mjml
        assert 'container-background-color="#222222"' in mjml

    def test_build_mjml_custom_theme_replaces_defaults(self) -> None:
        """The custom render does not fall back to white-minimal values."""
        mjml = build_mjml(_elements(), CUSTOM_THEME)

        assert 'background-color="#FFFFFF" border="1px solid #E5E7EB"' not in mjml
        assert "font-size:17px" not in mjml


class TestThemeContextIsolation:
    """The theme context is scoped to one build and never leaks."""

    def test_use_theme_exposes_active_theme(self) -> None:
        """Inside the context, current_theme returns the resolved theme."""
        with use_theme(CUSTOM_THEME):
            assert current_theme() is CUSTOM_THEME

    def test_use_theme_resets_after_exit(self) -> None:
        """Leaving the context restores the documented defaults."""
        with use_theme(CUSTOM_THEME):
            pass

        assert current_theme() == Theme()

    def test_sequential_builds_do_not_leak_theme(self) -> None:
        """A custom build followed by a default build keeps the defaults."""
        custom_mjml = build_mjml(_elements(), CUSTOM_THEME)
        default_mjml = build_mjml(_elements())

        assert "#202020" in custom_mjml
        assert "#202020" not in default_mjml
        assert 'background-color="#FFFFFF"' in default_mjml

    def test_nested_builds_restore_the_outer_theme(self) -> None:
        """A nested build resets to the theme active before it started."""
        with use_theme(CUSTOM_THEME):
            build_mjml(_elements())

            assert current_theme() is CUSTOM_THEME


class TestCompileMjmlSmoke:
    """compile_mjml emits the themed card without touching the parser."""

    def test_compile_mjml_includes_card_and_typography(self) -> None:
        """The compiled HTML carries the wrapper border, radius and scale."""
        html = compile_mjml(_elements())

        assert "border:1px solid #E5E7EB" in html
        assert "border-radius:12px" in html
        assert "max-width:600px" in html
        assert "font-family:Arial" in html
        assert "<th" in html
        assert "<pre><code>" in html
