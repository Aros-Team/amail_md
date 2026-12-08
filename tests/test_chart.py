"""
Tests for the ``chart`` data component.

These tests pin the contract in ``docs/planning/contracts.md`` and
``docs/email-structure.md``: the model, the builder (including the graceful
``List`` fallback for malformed bodies), the themed proportional bar table, the
plaintext bars, the linter leaf behavior and the end-to-end pipeline.

Test naming: ``test_<unit>_<behavior>_<condition>``.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

import pytest

from amail_md import markdown_to_email, verify_markdown
from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.chart import Chart, ChartItem
from amail_md.core.models.email_structure.list import List
from amail_md.core.models.theme import Theme
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.plaintext import render_plaintext
from amail_md.core.services.segmenter.builders.chart import build_chart
from amail_md.core.services.segmenter.registry import BUILDER_REGISTRY
from amail_md.infrastructure.adapters.mjml.nodes.chart import render_chart
from amail_md.infrastructure.adapters.mjml.registry import RENDER_REGISTRY
from amail_md.infrastructure.adapters.mjml.theme_context import use_theme
from amail_md.infrastructure.adapters.parser import get_parser


def _parse(source: str) -> GenericToken:
    """Parse ``source`` and return its single directive token."""
    return get_parser().parse(source)[0]


class TestChartModel:
    """The Chart model stores immutable ChartItem values."""

    def test_chart_item_stores_label_and_value(self) -> None:
        """A ChartItem exposes its label and float value unchanged."""
        item = ChartItem(label="Groceries", value=420.0)

        assert (item.label, item.value) == ("Groceries", 420.0)

    def test_chart_inherits_from_email_structure(self) -> None:
        """Chart is a real EmailStructure node."""
        assert issubclass(Chart, EmailStructure)

    def test_chart_items_default_to_empty(self) -> None:
        """A bare Chart has no items."""
        assert Chart().items == []

    def test_chart_stores_items_in_order(self) -> None:
        """Chart keeps the items it is given, in order."""
        first = ChartItem(label="A", value=1.0)
        second = ChartItem(label="B", value=2.0)

        assert Chart(items=[first, second]).items == [first, second]


class TestChartBuilder:
    """``chart`` tokens become Chart with parsed label/value pairs."""

    def test_build_chart_returns_chart_with_stamped_position(self) -> None:
        """A chart token yields a Chart at the directive line and column."""
        token = _parse("::: chart\n- Groceries: 420\n- Dining: 260\n:::\n")

        chart = build_chart(token)

        assert isinstance(chart, Chart)
        assert (chart.line, chart.column) == (1, 1)
        assert chart.items == [
            ChartItem(label="Groceries", value=420.0),
            ChartItem(label="Dining", value=260.0),
        ]

    def test_build_chart_parses_decimal_values(self) -> None:
        """A decimal value after the colon becomes a float."""
        token = _parse("::: chart\n- Price: 19.99\n:::\n")

        chart = build_chart(token)

        assert isinstance(chart, Chart)
        assert chart.items == [ChartItem(label="Price", value=19.99)]

    def test_build_chart_trims_halves_and_flattens_inline_html(self) -> None:
        """Surrounding whitespace is trimmed and Markdown flattens to text."""
        token = _parse("::: chart\n- **Groceries**  :   420\n:::\n")

        chart = build_chart(token)

        assert isinstance(chart, Chart)
        assert chart.items == [ChartItem(label="Groceries", value=420.0)]
        assert "<strong>" not in chart.items[0].label

    @pytest.mark.parametrize(
        "body",
        [
            "- Debt: -20",
            "- Missing: n/a",
            "- Empty:",
            "- No separator 10",
            "- NaN: nan",
            "- Infinite: inf",
        ],
    )
    def test_build_chart_invalid_items_fall_back_to_the_list(self, body: str) -> None:
        """A negative, non-numeric or missing value returns the parsed List."""
        token = _parse(f"::: chart\n{body}\n:::\n")

        fallback = build_chart(token)

        assert isinstance(fallback, List)
        assert not isinstance(fallback, Chart)

    def test_build_chart_non_negative_matrix_case(self) -> None:
        """A negative value keeps every authored line in the List fallback."""
        token = _parse("::: chart\n- Debt: -20\n:::\n")

        fallback = build_chart(token)

        assert isinstance(fallback, List)
        assert fallback.items == ["Debt: -20"]

    def test_build_chart_extra_block_falls_back_to_the_list(self) -> None:
        """A list plus extra content returns a List with every authored line."""
        token = _parse("::: chart\n- A: 1\n\nExtra\n:::\n")

        fallback = build_chart(token)

        assert isinstance(fallback, List)
        assert fallback.items == ["A: 1", "Extra"]

    def test_build_chart_body_without_a_list_falls_back_to_a_list(self) -> None:
        """A non-list body is returned as a one-item List, never ``:::``."""
        token = _parse("::: chart\nNot a list\n:::\n")

        fallback = build_chart(token)

        assert isinstance(fallback, List)
        assert fallback.items == ["Not a list"]

    def test_build_chart_empty_body_falls_back_to_an_empty_list(self) -> None:
        """An empty body yields an empty List fallback."""
        token = _parse("::: chart\n:::\n")

        fallback = build_chart(token)

        assert isinstance(fallback, List)
        assert fallback.items == []

    def test_chart_builder_is_registered(self) -> None:
        """The segmenter dispatches ``chart`` tokens to build_chart."""
        assert BUILDER_REGISTRY["chart"] is build_chart


class TestChartMjmlNode:
    """A Chart renders as themed, email-safe proportional bars inside ``mj-text``."""

    def test_render_chart_emits_one_row_per_item(self) -> None:
        """Each item contributes one label cell and its bar row."""
        chart = Chart(
            items=[
                ChartItem(label="Groceries", value=420.0),
                ChartItem(label="Dining", value=260.0),
            ]
        )

        result = render_chart(chart)

        assert result.count("text-overflow:ellipsis") == 2
        assert result.startswith("<mj-text>")
        assert result.endswith("</mj-text>")

    def test_render_chart_scales_bars_against_the_maximum(self) -> None:
        """The largest value fills the track; the others scale proportionally."""
        chart = Chart(
            items=[
                ChartItem(label="Groceries", value=420.0),
                ChartItem(label="Dining", value=260.0),
            ]
        )

        result = render_chart(chart)

        assert 'width="100%"' in result
        assert 'width="61.9%"' in result
        assert "width:61.9%" in result

    def test_render_chart_uses_label_track_and_value_cells(self) -> None:
        """The row carries a 30% label, a 55% track and a right-aligned value."""
        chart = Chart(items=[ChartItem(label="Groceries", value=420.0)])

        result = render_chart(chart)

        assert "width:30%" in result
        assert "width:55%" in result
        assert "width:15%" in result
        assert "text-align:right" in result
        assert "text-overflow:ellipsis" in result

    def test_render_chart_bar_uses_theme_tokens(self) -> None:
        """The track and bar carry the documented theme colors and height."""
        chart = Chart(items=[ChartItem(label="Groceries", value=420.0)])

        result = render_chart(chart)

        assert "background:#F9FAFB" in result
        assert "border:1px solid #E5E7EB" in result
        assert "height:10px" in result
        assert "background:#0F766E" in result
        assert "color:#6B7280" in result
        assert "color:#111827" in result

    def test_render_chart_zero_value_draws_no_bar(self) -> None:
        """A series of zeros leaves every bar empty without dividing by zero."""
        chart = Chart(
            items=[
                ChartItem(label="A", value=0.0),
                ChartItem(label="B", value=0.0),
            ]
        )

        result = render_chart(chart)

        assert result.count("text-overflow:ellipsis") == 2
        assert "background:#0F766E;height:10px" not in result
        assert "nan" not in result.lower()
        assert "inf" not in result.lower()

    def test_render_chart_zero_between_values_draws_only_positive_bars(self) -> None:
        """A zero item is empty while the positive item keeps its bar."""
        chart = Chart(
            items=[
                ChartItem(label="A", value=10.0),
                ChartItem(label="B", value=0.0),
            ]
        )

        result = render_chart(chart)

        assert result.count("background:#0F766E;height:10px") == 1

    def test_render_chart_uses_custom_theme_tokens(self) -> None:
        """A custom theme overrides the bar table tokens."""
        chart = Chart(items=[ChartItem(label="A", value=5.0)])

        with use_theme(
            Theme(
                accent_color="#FF0000",
                muted_color="#00FF00",
                text_color="#0000FF",
                table_header_background="#111111",
                border_color="#222222",
                border_radius="3px",
            )
        ):
            result = render_chart(chart)

        assert "background:#111111" in result
        assert "border:1px solid #222222" in result
        assert "border-radius:3px" in result
        assert "background:#FF0000" in result
        assert "color:#00FF00" in result
        assert "color:#0000FF" in result

    def test_render_chart_escapes_the_label(self) -> None:
        """The label is HTML-escaped, never inserted as markup."""
        chart = Chart(items=[ChartItem(label="<b>A</b>", value=1.0)])

        result = render_chart(chart)

        assert "&lt;b&gt;A&lt;/b&gt;" in result
        assert "<b>A</b>" not in result

    def test_render_chart_formats_integral_values_without_a_decimal(self) -> None:
        """A float value such as 420.0 is displayed as ``420``."""
        chart = Chart(items=[ChartItem(label="A", value=420.0)])

        result = render_chart(chart)

        assert ">420</td>" in result
        assert "420.0" not in result

    def test_render_chart_uses_no_images_or_svg(self) -> None:
        """Bars are pure HTML tables, never images or SVG."""
        result = render_chart(Chart(items=[ChartItem(label="A", value=1.0)]))

        assert "<img" not in result
        assert "<svg" not in result

    def test_chart_node_is_registered(self) -> None:
        """The MJML registry dispatches the Chart model."""
        assert RENDER_REGISTRY[Chart] is render_chart


class TestChartPlaintext:
    """Chart renders one proportional bar line per item."""

    def test_render_chart_plaintext_bars_scale_to_ten_blocks(self) -> None:
        """The maximum draws ten blocks and other values round proportionally."""
        chart = Chart(
            items=[
                ChartItem(label="Groceries", value=420.0),
                ChartItem(label="Dining", value=260.0),
            ]
        )

        assert render_plaintext([chart]) == (
            "Groceries: ██████████ 420\nDining: ██████ 260\n"
        )

    def test_render_chart_plaintext_all_zeros_draw_no_bars(self) -> None:
        """A series of only zeros has no block characters."""
        chart = Chart(
            items=[
                ChartItem(label="A", value=0.0),
                ChartItem(label="B", value=0.0),
            ]
        )

        assert render_plaintext([chart]) == "A: 0\nB: 0\n"

    def test_render_chart_plaintext_small_positive_value_keeps_one_block(self) -> None:
        """A tiny positive value still draws at least one block."""
        chart = Chart(
            items=[
                ChartItem(label="Big", value=1000.0),
                ChartItem(label="Tiny", value=1.0),
            ]
        )

        assert render_plaintext([chart]).splitlines()[1] == "Tiny: █ 1"

    def test_render_chart_plaintext_formats_decimals(self) -> None:
        """A decimal value keeps its fractional part in the plaintext line."""
        chart = Chart(items=[ChartItem(label="Rate", value=2.1)])

        assert render_plaintext([chart]) == "Rate: ██████████ 2.1\n"


class TestChartLinter:
    """Chart is a linter leaf with no nested EmailStructure children."""

    def test_verify_markdown_chart_has_no_findings(self) -> None:
        """A valid chart block is lint-clean."""
        assert verify_markdown("::: chart\n- Groceries: 420\n:::\n") == []


class TestChartEndToEnd:
    """Chart reaches the compiled HTML and plaintext without directive markers."""

    def test_markdown_to_email_renders_proportional_bars(self) -> None:
        """The pipeline emits the bar table and never leaks ``:::``."""
        source = "::: chart\n- Groceries: 420\n- Dining: 260\n:::\n"

        result = markdown_to_email(source)

        html = result["html"]
        assert html.count("Groceries") == 1
        assert html.count("Dining") == 1
        assert "background:#0F766E" in html
        assert 'width="61.9%"' in html
        assert ":::" not in html
        assert result["text"] == ("Groceries: ██████████ 420\nDining: ██████ 260\n")
        assert ":::" not in result["text"]
        assert result["warnings"] == []

    def test_markdown_to_email_invalid_chart_falls_back_to_a_list(self) -> None:
        """An invalid value keeps the authored line and drops no content."""
        result = markdown_to_email("::: chart\n- Debt: -20\n:::\n")

        assert ":::" not in result["html"]
        assert "Debt" in result["html"]
        assert result["text"] == "- Debt: -20\n"
        assert ":::" not in result["text"]
