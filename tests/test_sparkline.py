"""
Tests for the ``sparkline`` data component.

These tests pin the contract in ``docs/planning/contracts.md`` and
``docs/email-structure.md``: the model, the builder (including the graceful
``List`` fallback for malformed bodies), the eight-level Unicode glyph run, the
plaintext trend, the linter leaf behavior and the end-to-end pipeline.

Test naming: ``test_<unit>_<behavior>_<condition>``.
AAA pattern: Arrange -> Act -> Assert.
"""

# ruff: noqa: RUF001, RUF002 — assertions compare intentional Unicode range glyphs.

from __future__ import annotations

import pytest

from amail_md import markdown_to_email, verify_markdown
from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.list import List
from amail_md.core.models.email_structure.sparkline import Sparkline
from amail_md.core.models.theme import Theme
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.plaintext import render_plaintext
from amail_md.core.services.segmenter.builders.sparkline import build_sparkline
from amail_md.core.services.segmenter.registry import BUILDER_REGISTRY
from amail_md.infrastructure.adapters.mjml.nodes.sparkline import render_sparkline
from amail_md.infrastructure.adapters.mjml.registry import RENDER_REGISTRY
from amail_md.infrastructure.adapters.mjml.theme_context import use_theme
from amail_md.infrastructure.adapters.parser import get_parser


def _parse(source: str) -> GenericToken:
    """Parse ``source`` and return its single directive token."""
    return get_parser().parse(source)[0]


class TestSparklineModel:
    """The Sparkline model stores an ordered list of float values."""

    def test_sparkline_inherits_from_email_structure(self) -> None:
        """Sparkline is a real EmailStructure node."""
        assert issubclass(Sparkline, EmailStructure)

    def test_sparkline_values_default_to_empty(self) -> None:
        """A bare Sparkline has no values."""
        assert Sparkline().values == []

    def test_sparkline_stores_values_in_order(self) -> None:
        """Sparkline keeps the values it is given, in order."""
        assert Sparkline(values=[12.0, 18.0, 15.0]).values == [12.0, 18.0, 15.0]


class TestSparklineBuilder:
    """``sparkline`` tokens become Sparkline with parsed numeric values."""

    def test_build_sparkline_single_value_matrix_case(self) -> None:
        """``- 12`` yields a Sparkline with one value, at the directive line."""
        token = _parse("::: sparkline\n- 12\n:::\n")

        sparkline = build_sparkline(token)

        assert isinstance(sparkline, Sparkline)
        assert (sparkline.line, sparkline.column) == (1, 1)
        assert sparkline.values == [12.0]

    def test_build_sparkline_parses_values_in_order(self) -> None:
        """Every list item becomes one float in source order."""
        token = _parse("::: sparkline\n- 12\n- 18\n- 15\n- 22\n- 28\n:::\n")

        sparkline = build_sparkline(token)

        assert isinstance(sparkline, Sparkline)
        assert sparkline.values == [12.0, 18.0, 15.0, 22.0, 28.0]

    def test_build_sparkline_accepts_negative_and_zero_values(self) -> None:
        """Negative and zero values are valid sparkline points."""
        token = _parse("::: sparkline\n- 0\n- -3\n- 4.5\n:::\n")

        sparkline = build_sparkline(token)

        assert isinstance(sparkline, Sparkline)
        assert sparkline.values == [0.0, -3.0, 4.5]

    @pytest.mark.parametrize("body", ["- high", "- 12 extra", "- NaN: nan"])
    def test_build_sparkline_invalid_items_fall_back_to_the_list(
        self, body: str
    ) -> None:
        """A non-numeric or non-finite value returns the parsed List."""
        token = _parse(f"::: sparkline\n{body}\n:::\n")

        fallback = build_sparkline(token)

        assert isinstance(fallback, List)
        assert not isinstance(fallback, Sparkline)

    def test_build_sparkline_non_numeric_matrix_case(self) -> None:
        """``- high`` keeps the authored line in the List fallback."""
        token = _parse("::: sparkline\n- high\n:::\n")

        fallback = build_sparkline(token)

        assert isinstance(fallback, List)
        assert fallback.items == ["high"]

    def test_build_sparkline_task_list_falls_back_to_the_list(self) -> None:
        """A task list is not a plain numeric list and falls back."""
        token = _parse("::: sparkline\n- [x] 12\n:::\n")

        fallback = build_sparkline(token)

        assert isinstance(fallback, List)
        assert fallback.task_states == [True]

    def test_build_sparkline_extra_block_falls_back_to_the_list(self) -> None:
        """A list plus extra content returns a List with every authored line."""
        token = _parse("::: sparkline\n- 1\n\nExtra\n:::\n")

        fallback = build_sparkline(token)

        assert isinstance(fallback, List)
        assert fallback.items == ["1", "Extra"]

    def test_build_sparkline_body_without_a_list_falls_back_to_a_list(self) -> None:
        """A non-list body is returned as a one-item List, never ``:::``."""
        token = _parse("::: sparkline\nNot a list\n:::\n")

        fallback = build_sparkline(token)

        assert isinstance(fallback, List)
        assert fallback.items == ["Not a list"]

    def test_build_sparkline_empty_body_falls_back_to_an_empty_list(self) -> None:
        """An empty body yields an empty List fallback."""
        token = _parse("::: sparkline\n:::\n")

        fallback = build_sparkline(token)

        assert isinstance(fallback, List)
        assert fallback.items == []

    def test_sparkline_builder_is_registered(self) -> None:
        """The segmenter dispatches ``sparkline`` tokens to build_sparkline."""
        assert BUILDER_REGISTRY["sparkline"] is build_sparkline


class TestSparklineMjmlNode:
    """A Sparkline renders as an accessible themed glyph run inside ``mj-text``."""

    def test_render_sparkline_emits_one_glyph_per_value(self) -> None:
        """A five-point series renders five block glyphs."""
        sparkline = Sparkline(values=[12.0, 18.0, 15.0, 22.0, 28.0])

        result = render_sparkline(sparkline)

        assert ">▁▄▂▅█</span>" in result
        assert result.startswith("<mj-text>")
        assert result.endswith("</mj-text>")

    def test_render_sparkline_normalizes_min_to_max(self) -> None:
        """The minimum maps to ``▁`` and the maximum to ``█``."""
        sparkline = Sparkline(values=[0.0, 100.0])

        result = render_sparkline(sparkline)

        assert ">▁█</span>" in result

    def test_render_sparkline_all_equal_uses_the_middle_block(self) -> None:
        """Equal values have no range, so every glyph is the middle block ``▄``."""
        sparkline = Sparkline(values=[5.0, 5.0, 5.0])

        result = render_sparkline(sparkline)

        assert ">▄▄▄</span>" in result

    def test_render_sparkline_wraps_glyphs_in_an_accessible_span(self) -> None:
        """The glyph run carries role=img and a values/range aria label."""
        sparkline = Sparkline(values=[12.0, 18.0, 15.0, 22.0, 28.0])

        result = render_sparkline(sparkline)

        assert 'role="img"' in result
        assert 'aria-label="Sparkline of 12, 18, 15, 22, 28; range 12 to 28"' in result

    def test_render_sparkline_shows_the_range_caption(self) -> None:
        """A visible caption states the min-max range with an en dash."""
        sparkline = Sparkline(values=[12.0, 18.0, 15.0, 22.0, 28.0])

        result = render_sparkline(sparkline)

        assert ">12–28</span>" in result

    def test_render_sparkline_uses_the_accent_color(self) -> None:
        """Glyphs use ``accent_color`` and the caption uses ``muted_color``."""
        sparkline = Sparkline(values=[1.0, 2.0])

        result = render_sparkline(sparkline)

        assert "color:#0F766E;font-size:20px" in result
        assert "color:#6B7280;font-size:13px" in result

    def test_render_sparkline_uses_custom_theme_tokens(self) -> None:
        """A custom theme overrides the glyph and caption colors."""
        sparkline = Sparkline(values=[1.0, 2.0])

        with use_theme(Theme(accent_color="#FF0000", muted_color="#00FF00")):
            result = render_sparkline(sparkline)

        assert "color:#FF0000" in result
        assert "color:#00FF00" in result

    def test_render_sparkline_uses_no_images_or_svg(self) -> None:
        """The sparkline is text glyphs, never images or SVG."""
        result = render_sparkline(Sparkline(values=[1.0, 2.0]))

        assert "<img" not in result
        assert "<svg" not in result

    def test_sparkline_node_is_registered(self) -> None:
        """The MJML registry dispatches the Sparkline model."""
        assert RENDER_REGISTRY[Sparkline] is render_sparkline


class TestSparklinePlaintext:
    """Sparkline renders the glyph run followed by the numeric range."""

    def test_render_sparkline_plaintext_glyphs_and_range(self) -> None:
        """The plaintext line repeats the HTML glyph run plus ``min–max``."""
        sparkline = Sparkline(values=[12.0, 18.0, 15.0, 22.0, 28.0])

        assert render_plaintext([sparkline]) == "▁▄▂▅█ 12–28\n"

    def test_render_sparkline_plaintext_equal_values(self) -> None:
        """Equal values keep the middle glyph and a single-value range."""
        sparkline = Sparkline(values=[5.0, 5.0, 5.0])

        assert render_plaintext([sparkline]) == "▄▄▄ 5–5\n"

    def test_render_sparkline_plaintext_single_value(self) -> None:
        """A one-point series is the middle glyph plus its single-value range."""
        sparkline = Sparkline(values=[12.0])

        assert render_plaintext([sparkline]) == "▄ 12–12\n"

    def test_render_sparkline_plaintext_decimal_range(self) -> None:
        """Decimal endpoints keep their fractional part in the range."""
        sparkline = Sparkline(values=[1.5, 2.5])

        assert render_plaintext([sparkline]) == "▁█ 1.5–2.5\n"


class TestSparklineLinter:
    """Sparkline is a linter leaf with no nested EmailStructure children."""

    def test_verify_markdown_sparkline_has_no_findings(self) -> None:
        """A valid sparkline block is lint-clean."""
        assert verify_markdown("::: sparkline\n- 12\n- 18\n:::\n") == []


class TestSparklineEndToEnd:
    """Sparkline reaches the compiled HTML and plaintext without markers."""

    def test_markdown_to_email_renders_glyph_run(self) -> None:
        """The pipeline emits the accessible glyph run and never leaks ``:::``."""
        source = "::: sparkline\n- 12\n- 18\n- 15\n- 22\n- 28\n:::\n"

        result = markdown_to_email(source)

        html = result["html"]
        assert "▁▄▂▅█" in html
        assert 'role="img"' in html
        assert "range 12 to 28" in html
        assert "color:#0F766E" in html
        assert ":::" not in html
        assert result["text"] == "▁▄▂▅█ 12–28\n"
        assert ":::" not in result["text"]
        assert result["warnings"] == []

    def test_markdown_to_email_invalid_sparkline_falls_back_to_a_list(self) -> None:
        """An invalid value keeps the authored line and drops no content."""
        result = markdown_to_email("::: sparkline\n- high\n:::\n")

        assert ":::" not in result["html"]
        assert "high" in result["html"]
        assert result["text"] == "- high\n"
        assert ":::" not in result["text"]
