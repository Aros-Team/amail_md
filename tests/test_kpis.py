"""
Tests for the ``kpis`` data component.

These tests pin the contract in ``docs/planning/contracts.md`` and
``docs/email-structure.md``: the model, the builder (including the graceful
``List`` fallback for malformed bodies), the themed HTML tiles, the plaintext
lines, the linter leaf behavior and the end-to-end pipeline.

Test naming: ``test_<unit>_<behavior>_<condition>``.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

import pytest

from amail_md import markdown_to_email, verify_markdown
from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.kpis import KpiItem, Kpis
from amail_md.core.models.email_structure.list import List
from amail_md.core.models.theme import Theme
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.linter.engine import Linter, iter_elements
from amail_md.core.services.plaintext import render_plaintext
from amail_md.core.services.segmenter.builders.kpis import build_kpis
from amail_md.core.services.segmenter.registry import BUILDER_REGISTRY
from amail_md.infrastructure.adapters.mjml.nodes.kpis import render_kpis
from amail_md.infrastructure.adapters.mjml.registry import RENDER_REGISTRY
from amail_md.infrastructure.adapters.mjml.theme_context import use_theme
from amail_md.infrastructure.adapters.parser import get_parser


def _parse(source: str) -> GenericToken:
    """Parse ``source`` and return its single directive token."""
    return get_parser().parse(source)[0]


class TestKpisModel:
    """The Kpis model stores immutable KpiItem values."""

    def test_kpi_item_stores_label_and_value(self) -> None:
        """A KpiItem exposes its label and value unchanged."""
        item = KpiItem(label="Revenue", value="$12,400")

        assert (item.label, item.value) == ("Revenue", "$12,400")

    def test_kpis_inherits_from_email_structure(self) -> None:
        """Kpis is a real EmailStructure node."""
        assert issubclass(Kpis, EmailStructure)

    def test_kpis_items_default_to_empty(self) -> None:
        """A bare Kpis has no items."""
        assert Kpis().items == []

    def test_kpis_stores_items_in_order(self) -> None:
        """Kpis keeps the items it is given, in order."""
        first = KpiItem(label="A", value="1")
        second = KpiItem(label="B", value="2")

        assert Kpis(items=[first, second]).items == [first, second]


class TestKpisBuilder:
    """``kpis`` tokens become Kpis with parsed label/value pairs."""

    def test_build_kpis_returns_kpis_with_stamped_position(self) -> None:
        """A kpis token yields a Kpis at the directive line and column."""
        token = _parse("::: kpis\n- Revenue: $12,400\n- Customers: 1,240\n:::\n")

        kpis = build_kpis(token)

        assert isinstance(kpis, Kpis)
        assert (kpis.line, kpis.column) == (1, 1)
        assert kpis.items == [
            KpiItem(label="Revenue", value="$12,400"),
            KpiItem(label="Customers", value="1,240"),
        ]

    def test_build_kpis_splits_each_item_at_the_first_colon(self) -> None:
        """The first colon separates label from value, keeping later colons."""
        token = _parse("::: kpis\n- Ratio: 3:1\n:::\n")

        kpis = build_kpis(token)

        assert isinstance(kpis, Kpis)
        assert kpis.items == [KpiItem(label="Ratio", value="3:1")]

    def test_build_kpis_trims_label_and_value(self) -> None:
        """Surrounding whitespace around either half is removed."""
        token = _parse("::: kpis\n- Revenue  :   $1\n:::\n")

        kpis = build_kpis(token)

        assert isinstance(kpis, Kpis)
        assert kpis.items == [KpiItem(label="Revenue", value="$1")]

    def test_build_kpis_flattens_inline_html(self) -> None:
        """Inline Markdown is flattened to plain text before splitting."""
        token = _parse("::: kpis\n- **Revenue**: $12,400\n:::\n")

        kpis = build_kpis(token)

        assert isinstance(kpis, Kpis)
        assert kpis.items == [KpiItem(label="Revenue", value="$12,400")]
        assert "<strong>" not in kpis.items[0].label

    def test_build_kpis_falls_back_to_the_list_without_a_colon(self) -> None:
        """An item without ``:`` returns the parsed List, not a Kpis."""
        token = _parse("::: kpis\n- Revenue $12,400\n:::\n")

        fallback = build_kpis(token)

        assert isinstance(fallback, List)
        assert not isinstance(fallback, Kpis)
        assert fallback.items == ["Revenue $12,400"]

    @pytest.mark.parametrize("body", ["- : 5", "- Revenue:"])
    def test_build_kpis_falls_back_for_empty_label_or_value(self, body: str) -> None:
        """An empty half makes the whole block fall back to the List."""
        token = _parse(f"::: kpis\n{body}\n:::\n")

        fallback = build_kpis(token)

        assert isinstance(fallback, List)
        assert not isinstance(fallback, Kpis)

    def test_build_kpis_falls_back_for_a_body_without_a_list(self) -> None:
        """A non-list body is returned as a one-item List, never ``:::``."""
        token = _parse("::: kpis\nNot a list\n:::\n")

        fallback = build_kpis(token)

        assert isinstance(fallback, List)
        assert fallback.items == ["Not a list"]

    def test_build_kpis_falls_back_for_extra_blocks(self) -> None:
        """A list plus extra content falls back to a List with every line."""
        token = _parse("::: kpis\n- Revenue: 1\n\nExtra\n:::\n")

        fallback = build_kpis(token)

        assert isinstance(fallback, List)
        assert fallback.items == ["Revenue: 1", "Extra"]

    def test_build_kpis_falls_back_for_an_empty_body(self) -> None:
        """An empty body yields an empty List fallback."""
        token = _parse("::: kpis\n:::\n")

        fallback = build_kpis(token)

        assert isinstance(fallback, List)
        assert fallback.items == []

    def test_kpis_builder_is_registered(self) -> None:
        """The segmenter dispatches ``kpis`` tokens to build_kpis."""
        assert BUILDER_REGISTRY["kpis"] is build_kpis


class TestKpisMjmlNode:
    """A Kpis renders as themed, email-safe HTML tiles inside ``mj-text``."""

    def test_render_kpis_three_items_use_a_three_column_grid(self) -> None:
        """Three items become three cells at 33.33% width."""
        kpis = Kpis(
            items=[
                KpiItem(label="Revenue", value="$12,400"),
                KpiItem(label="Customers", value="1,240"),
                KpiItem(label="Churn", value="2.1%"),
            ]
        )

        result = render_kpis(kpis)

        assert result.count("width:33.33%") == 3
        assert result.count("<tr>") == 1
        assert result.startswith("<mj-text>")
        assert result.endswith("</mj-text>")

    def test_render_kpis_two_items_use_two_half_width_cells(self) -> None:
        """Two items become two cells at 50% width."""
        kpis = Kpis(
            items=[
                KpiItem(label="A", value="1"),
                KpiItem(label="B", value="2"),
            ]
        )

        result = render_kpis(kpis)

        assert result.count("width:50%") == 2
        assert "33.33%" not in result

    def test_render_kpis_single_item_uses_the_full_width(self) -> None:
        """A lone KPI uses the full content width."""
        kpis = Kpis(items=[KpiItem(label="A", value="1")])

        result = render_kpis(kpis)

        assert "width:100%" in result

    def test_render_kpis_tile_uses_theme_tokens(self) -> None:
        """The tile carries the documented surface, value and caption styles."""
        kpis = Kpis(items=[KpiItem(label="Revenue", value="$12,400")])

        result = render_kpis(kpis)

        assert "background:#F9FAFB" in result
        assert "border:1px solid #E5E7EB" in result
        assert "border-radius:10px" in result
        assert "padding:12px" in result
        assert "font-size:24px;font-weight:700" in result
        assert "color:#0F766E" in result
        assert "font-size:13px" in result
        assert "color:#6B7280" in result

    def test_render_kpis_value_never_wraps(self) -> None:
        """Money values keep their 24px face on one line with tight tracking."""
        kpis = Kpis(items=[KpiItem(label="Available balance", value="$4,905.20")])

        result = render_kpis(kpis)

        assert (
            "font-size:24px;font-weight:700;line-height:1.2;white-space:nowrap;"
            "letter-spacing:-0.2px;color:#0F766E;"
        ) in result
        assert ">$4,905.20</div>" in result

    def test_render_kpis_uses_custom_theme_tokens(self) -> None:
        """A custom theme overrides every tile token."""
        kpis = Kpis(items=[KpiItem(label="A", value="1")])

        with use_theme(
            Theme(
                accent_color="#FF0000",
                muted_color="#00FF00",
                table_header_background="#111111",
                border_color="#222222",
                border_radius="3px",
            )
        ):
            result = render_kpis(kpis)

        assert "background:#111111" in result
        assert "border:1px solid #222222" in result
        assert "border-radius:3px" in result
        assert "color:#FF0000" in result
        assert "color:#00FF00" in result

    def test_render_kpis_escapes_label_and_value(self) -> None:
        """Label and value are HTML-escaped, never inserted as markup."""
        kpis = Kpis(items=[KpiItem(label="<b>Label</b>", value="<script>x</script>")])

        result = render_kpis(kpis)

        assert "&lt;b&gt;Label&lt;/b&gt;" in result
        assert "&lt;script&gt;x&lt;/script&gt;" in result
        assert "<script>" not in result
        assert "<b>Label</b>" not in result

    def test_render_kpis_uses_no_images_or_svg(self) -> None:
        """Tiles are pure HTML tables, never images or SVG."""
        result = render_kpis(Kpis(items=[KpiItem(label="A", value="1")]))

        assert "<img" not in result
        assert "<svg" not in result

    def test_kpis_node_is_registered(self) -> None:
        """The MJML registry dispatches the Kpis model."""
        assert RENDER_REGISTRY[Kpis] is render_kpis


class TestKpisPlaintext:
    """Kpis render as one ``Label: Value`` line per item."""

    def test_render_kpis_plaintext_lines(self) -> None:
        """Every KPI occupies one line in item order."""
        kpis = Kpis(
            items=[
                KpiItem(label="Revenue", value="$12,400"),
                KpiItem(label="Customers", value="1,240"),
            ]
        )

        assert render_plaintext([kpis]) == "Revenue: $12,400\nCustomers: 1,240\n"

    def test_render_kpis_plaintext_single_item(self) -> None:
        """A single KPI is one line ending in one newline."""
        kpis = Kpis(items=[KpiItem(label="Churn", value="2.1%")])

        assert render_plaintext([kpis]) == "Churn: 2.1%\n"


class TestKpisLinter:
    """Kpis is a linter leaf with no nested EmailStructure children."""

    def test_linter_yields_kpis_without_recursing(self) -> None:
        """iter_elements returns the Kpis element itself and nothing else."""
        kpis = Kpis(items=[KpiItem(label="A", value="1")])

        assert list(iter_elements([kpis])) == [kpis]
        assert Linter().run([kpis]) == []

    def test_verify_markdown_kpis_has_no_findings(self) -> None:
        """A valid kpis block is lint-clean."""
        assert verify_markdown("::: kpis\n- Revenue: 1\n:::\n") == []


class TestKpisEndToEnd:
    """Kpis reach the compiled HTML and plaintext without directive markers."""

    def test_markdown_to_email_renders_kpi_tiles(self) -> None:
        """The pipeline emits one tile per KPI and never leaks ``:::``."""
        source = "::: kpis\n- Revenue: $12,400\n- Customers: 1,240\n:::\n"

        result = markdown_to_email(source)

        html = result["html"]
        assert html.count("Revenue") == 1
        assert html.count("$12,400") == 1
        assert "font-size:24px" in html
        assert "white-space:nowrap" in html
        assert "width:50%" in html
        assert ":::" not in html
        assert result["text"] == "Revenue: $12,400\nCustomers: 1,240\n"
        assert ":::" not in result["text"]
        assert result["warnings"] == []
