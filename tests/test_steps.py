"""
Tests for the ``steps`` data component.

These tests pin the contract in ``docs/planning/contracts.md`` and
``docs/email-structure.md``: the model, the builder state mapping, the themed
step tracker glyphs, the plaintext prefixes, the linter leaf behavior and the
end-to-end pipeline. Malformed bodies fall back to the parsed ``List`` so no
content is dropped and no ``:::`` marker leaks.

Test naming: ``test_<unit>_<behavior>_<condition>``.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

import pytest

from amail_md import markdown_to_email, verify_markdown
from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.list import List
from amail_md.core.models.email_structure.steps import StepItem, Steps
from amail_md.core.models.theme import Theme
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.linter.engine import Linter, iter_elements
from amail_md.core.services.plaintext import render_plaintext
from amail_md.core.services.segmenter.builders.steps import build_steps
from amail_md.core.services.segmenter.registry import BUILDER_REGISTRY
from amail_md.infrastructure.adapters.mjml.nodes.steps import render_steps
from amail_md.infrastructure.adapters.mjml.registry import RENDER_REGISTRY
from amail_md.infrastructure.adapters.mjml.theme_context import use_theme
from amail_md.infrastructure.adapters.parser import get_parser


def _parse(source: str) -> GenericToken:
    """Parse ``source`` and return its single directive token."""
    return get_parser().parse(source)[0]


class TestStepsModel:
    """The Steps model stores immutable StepItem values."""

    def test_step_item_stores_text_and_state(self) -> None:
        """A StepItem exposes its text and state unchanged."""
        item = StepItem(text="Account created", state="done")

        assert (item.text, item.state) == ("Account created", "done")

    def test_steps_inherits_from_email_structure(self) -> None:
        """Steps is a real EmailStructure node."""
        assert issubclass(Steps, EmailStructure)

    def test_steps_items_default_to_empty(self) -> None:
        """A bare Steps has no items."""
        assert Steps().items == []

    def test_steps_stores_items_in_order(self) -> None:
        """Steps keeps the items it is given, in order."""
        first = StepItem(text="A", state="done")
        second = StepItem(text="B", state="pending")

        assert Steps(items=[first, second]).items == [first, second]


class TestStepsBuilder:
    """``steps`` tokens map task checkboxes to done/current/pending states."""

    def test_build_steps_maps_states_and_stamps_position(self) -> None:
        """Checked items are done, the first unchecked is current, then pending."""
        token = _parse(
            "::: steps\n"
            "- [x] Account created\n"
            "- [x] Identity verified\n"
            "- [ ] Add a payment method\n"
            "- [ ] Invite your team\n"
            ":::\n"
        )

        steps = build_steps(token)

        assert isinstance(steps, Steps)
        assert (steps.line, steps.column) == (1, 1)
        assert steps.items == [
            StepItem(text="Account created", state="done"),
            StepItem(text="Identity verified", state="done"),
            StepItem(text="Add a payment method", state="current"),
            StepItem(text="Invite your team", state="pending"),
        ]

    def test_build_steps_all_checked_has_no_current_step(self) -> None:
        """A fully checked list has only done steps, with no current entry."""
        token = _parse("::: steps\n- [x] One\n- [x] Two\n:::\n")

        steps = build_steps(token)

        assert isinstance(steps, Steps)
        assert [item.state for item in steps.items] == ["done", "done"]
        assert "current" not in {item.state for item in steps.items}

    def test_build_steps_flattens_inline_html(self) -> None:
        """Inline Markdown inside a step is flattened to plain text."""
        token = _parse("::: steps\n- [x] **Verified**\n- [ ] _Next_\n:::\n")

        steps = build_steps(token)

        assert isinstance(steps, Steps)
        assert [item.text for item in steps.items] == ["Verified", "Next"]
        assert "<strong>" not in steps.items[0].text

    def test_build_steps_mixed_list_falls_back_to_the_list(self) -> None:
        """A normal item mixed with tasks returns the parsed List."""
        token = _parse("::: steps\n- [x] Done\n- Plain text\n:::\n")

        fallback = build_steps(token)

        assert isinstance(fallback, List)
        assert not isinstance(fallback, Steps)
        assert fallback.items == ["Done", "Plain text"]
        assert fallback.task_states == [True, None]

    def test_build_steps_normal_bullets_fall_back_to_the_list(self) -> None:
        """A non-task list returns the parsed List."""
        token = _parse("::: steps\n- One\n- Two\n:::\n")

        fallback = build_steps(token)

        assert isinstance(fallback, List)
        assert fallback.items == ["One", "Two"]

    def test_build_steps_body_without_a_list_falls_back_to_a_list(self) -> None:
        """A non-list body is returned as a one-item List, never ``:::``."""
        token = _parse("::: steps\nNot a list\n:::\n")

        fallback = build_steps(token)

        assert isinstance(fallback, List)
        assert fallback.items == ["Not a list"]

    def test_build_steps_empty_body_falls_back_to_an_empty_list(self) -> None:
        """An empty body yields an empty List fallback."""
        token = _parse("::: steps\n:::\n")

        fallback = build_steps(token)

        assert isinstance(fallback, List)
        assert fallback.items == []

    def test_steps_builder_is_registered(self) -> None:
        """The segmenter dispatches ``steps`` tokens to build_steps."""
        assert BUILDER_REGISTRY["steps"] is build_steps


class TestStepsMjmlNode:
    """A Steps renders as a themed text-glyph tracker inside ``mj-text``."""

    def test_render_steps_emits_one_row_per_step(self) -> None:
        """Each step contributes one table row."""
        steps = Steps(
            items=[
                StepItem(text="One", state="done"),
                StepItem(text="Two", state="current"),
                StepItem(text="Three", state="pending"),
            ]
        )

        result = render_steps(steps)

        assert result.count("<tr>") == 3
        assert result.startswith("<mj-text>")
        assert result.endswith("</mj-text>")

    def test_render_steps_uses_the_state_glyphs_and_labels(self) -> None:
        """Done/current/pending use the documented glyphs and aria labels."""
        steps = Steps(
            items=[
                StepItem(text="One", state="done"),
                StepItem(text="Two", state="current"),
                StepItem(text="Three", state="pending"),
            ]
        )

        result = render_steps(steps)

        assert 'aria-label="Done">✓</span>' in result
        assert 'aria-label="Current">→</span>' in result
        assert 'aria-label="Pending">○</span>' in result

    def test_render_steps_applies_state_colors(self) -> None:
        """Done uses accent/muted, current accent/bold, pending muted/text."""
        steps = Steps(
            items=[
                StepItem(text="One", state="done"),
                StepItem(text="Two", state="current"),
                StepItem(text="Three", state="pending"),
            ]
        )

        result = render_steps(steps)

        assert "color:#0F766E" in result
        assert "color:#6B7280" in result
        assert "color:#111827" in result
        assert "font-weight:600" in result

    def test_render_steps_uses_theme_typography_and_padding(self) -> None:
        """Rows take font size, line height and cell padding from the theme."""
        steps = Steps(
            items=[
                StepItem(text="One", state="done"),
                StepItem(text="Two", state="pending"),
            ]
        )

        with use_theme(
            Theme(
                font_size="19px",
                line_height="1.4",
                table_cell_padding="5px 7px",
                accent_color="#FF0000",
                muted_color="#00FF00",
                text_color="#0000FF",
            )
        ):
            result = render_steps(steps)

        assert "font-size:19px" in result
        assert "line-height:1.4" in result
        assert "padding:5px 7px" in result
        assert "color:#FF0000" in result
        assert "color:#00FF00" in result
        assert "color:#0000FF" in result

    def test_render_steps_escapes_step_text(self) -> None:
        """Step text is HTML-escaped, never inserted as markup."""
        steps = Steps(items=[StepItem(text="<script>x</script>", state="done")])

        result = render_steps(steps)

        assert "&lt;script&gt;x&lt;/script&gt;" in result
        assert "<script>" not in result

    def test_render_steps_uses_no_images_or_svg(self) -> None:
        """The tracker is a table of text glyphs, never images or SVG."""
        result = render_steps(Steps(items=[StepItem(text="One", state="done")]))

        assert "<img" not in result
        assert "<svg" not in result

    def test_steps_node_is_registered(self) -> None:
        """The MJML registry dispatches the Steps model."""
        assert RENDER_REGISTRY[Steps] is render_steps


class TestStepsPlaintext:
    """Steps render as bracketed text markers."""

    def test_render_steps_plaintext_prefixes(self) -> None:
        """Every state maps to its documented bracketed prefix."""
        steps = Steps(
            items=[
                StepItem(text="One", state="done"),
                StepItem(text="Two", state="current"),
                StepItem(text="Three", state="pending"),
            ]
        )

        assert render_plaintext([steps]) == "[x] One\n[→] Two\n[ ] Three\n"

    def test_render_steps_plaintext_all_done(self) -> None:
        """A fully done tracker has only ``[x]`` lines."""
        steps = Steps(items=[StepItem(text="One", state="done")])

        assert render_plaintext([steps]) == "[x] One\n"


class TestStepsLinter:
    """Steps is a linter leaf with no nested EmailStructure children."""

    def test_linter_yields_steps_without_recursing(self) -> None:
        """iter_elements returns the Steps element itself and nothing else."""
        steps = Steps(items=[StepItem(text="One", state="done")])

        assert list(iter_elements([steps])) == [steps]
        assert Linter().run([steps]) == []

    def test_verify_markdown_steps_has_no_findings(self) -> None:
        """A valid steps block is lint-clean."""
        assert verify_markdown("::: steps\n- [x] Done\n- [ ] Next\n:::\n") == []


class TestStepsEndToEnd:
    """Steps reach the compiled HTML and plaintext without directive markers."""

    @pytest.mark.parametrize(
        ("source", "text"),
        [
            (
                "::: steps\n- [x] Done\n- [ ] Next\n:::\n",
                "[x] Done\n[→] Next\n",
            ),
            (
                "::: steps\n- [x] One\n- [x] Two\n:::\n",
                "[x] One\n[x] Two\n",
            ),
        ],
    )
    def test_markdown_to_email_renders_step_tracker(
        self, source: str, text: str
    ) -> None:
        """The pipeline emits the tracker and never leaks ``:::``."""
        result = markdown_to_email(source)

        assert "✓" in result["html"]
        assert ":::" not in result["html"]
        assert result["text"] == text
        assert ":::" not in result["text"]
        assert result["warnings"] == []
