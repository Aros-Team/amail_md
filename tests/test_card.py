"""
Tests for the ``card`` and ``callout`` section-level containers.

These tests pin the contract documented in ``docs/planning/contracts.md`` and
``docs/email-structure.md``: the models, the segmenter builders, the MJML
section rendering (theme mapping and variant palettes), the plaintext renderers,
the linter recursion and the end-to-end pipeline. Every case is written before
the implementation, so a broken model, builder, node or walker fails the suite.

Test naming: ``test_<unit>_<behavior>_<condition>``.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

import pytest

from amail_md import markdown_to_email, verify_markdown
from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.button import Button
from amail_md.core.models.email_structure.callout import Callout
from amail_md.core.models.email_structure.card import Card
from amail_md.core.models.email_structure.heading import Heading
from amail_md.core.models.email_structure.link import Link
from amail_md.core.models.email_structure.paragraph import Paragraph
from amail_md.core.models.theme import Theme
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.linter.engine import Linter
from amail_md.core.services.plaintext import render_plaintext
from amail_md.core.services.segmenter.builders.callout import build_callout
from amail_md.core.services.segmenter.builders.card import build_card
from amail_md.infrastructure.adapters.mjml.nodes.callout import render_callout
from amail_md.infrastructure.adapters.mjml.nodes.card import render_card
from amail_md.infrastructure.adapters.mjml.theme_context import use_theme
from amail_md.infrastructure.adapters.parser import get_parser

SEMANTIC_CALLOUT_PALETTES = [
    ("success", "#ECFDF5", "#047857"),
    ("warning", "#FFFBEB", "#B45309"),
    ("error", "#FEF2F2", "#B91C1C"),
]


class _UnknownElement(EmailStructure):
    """An EmailStructure subclass with no registered MJML renderer."""


def _parse(source: str) -> GenericToken:
    """Parse ``source`` and return its single directive token."""
    return get_parser().parse(source)[0]


class TestCardModel:
    """The Card model is a section-level container of ordinary blocks."""

    def test_card_defaults_to_empty_children(self) -> None:
        """A bare Card has no children."""
        assert Card().children == []

    def test_card_stores_children_in_order(self) -> None:
        """Card keeps the elements it is given, in source order."""
        first = Paragraph(text="First")
        second = Paragraph(text="Second")

        assert Card(children=[first, second]).children == [first, second]


class TestCalloutModel:
    """The Callout model carries a semantic variant defaulting to info."""

    def test_callout_variant_defaults_to_info(self) -> None:
        """Without an authored variant the model reports ``info``."""
        assert Callout().variant == "info"

    def test_callout_stores_variant_and_children(self) -> None:
        """The authored variant and children reach the model unchanged."""
        body = Paragraph(text="Body")

        callout = Callout(children=[body], variant="warning")

        assert callout.variant == "warning"
        assert callout.children == [body]


class TestCardBuilder:
    """``card`` tokens become a Card with recursively segmented children."""

    def test_build_card_returns_card_with_stamped_position(self) -> None:
        """A card token yields a Card at the directive line and column."""
        token = _parse("::: card\n\nBody\n:::\n")

        card = build_card(token)

        assert isinstance(card, Card)
        assert (card.line, card.column) == (1, 1)

    def test_build_card_segments_children_with_authored_lines(self) -> None:
        """Heading and paragraph children keep their own source positions."""
        token = _parse("::: card\n### Title\n\nBody text.\n:::\n")

        card = build_card(token)

        assert [type(child).__name__ for child in card.children] == [
            "Heading",
            "Paragraph",
        ]
        assert card.children[0].text == "Title"
        assert card.children[0].line == 2
        assert card.children[1].text == "Body text."
        assert card.children[1].line == 4

    def test_build_card_empty_body_has_empty_children(self) -> None:
        """A card without body blocks yields an empty children list."""
        card = build_card(_parse("::: card\n:::\n"))

        assert card.children == []


class TestCalloutBuilder:
    """``callout`` tokens become a Callout with the authored variant."""

    def test_build_callout_defaults_variant_to_info(self) -> None:
        """An unqualified callout token yields the ``info`` variant."""
        token = _parse("::: callout\nBody\n:::\n")

        callout = build_callout(token)

        assert isinstance(callout, Callout)
        assert callout.variant == "info"
        assert callout.children[0].text == "Body"
        assert callout.children[0].line == 2

    @pytest.mark.parametrize("variant", ["info", "success", "warning", "error"])
    def test_build_callout_preserves_authored_variant(self, variant: str) -> None:
        """Every supported authored variant reaches the model unchanged."""
        token = _parse(f"::: callout {variant}\nBody\n:::\n")

        assert build_callout(token).variant == variant

    def test_build_callout_rejects_unknown_variant(self) -> None:
        """A variant outside the four supported values is a builder error."""
        token = GenericToken(type="callout", attrs={"variant": "danger"})

        with pytest.raises(ValueError, match="danger"):
            build_callout(token)

    def test_build_callout_recurses_into_children(self) -> None:
        """Callout children are real typed elements, not raw tokens."""
        token = _parse("::: callout warning\n### Title\n\nBody\n:::\n")

        callout = build_callout(token)

        assert isinstance(callout.children[0], Heading)
        assert callout.children[0].text == "Title"
        assert callout.children[1].text == "Body"


class TestContainerRegistries:
    """Both directives are registered in the segmenter and render registries."""

    def test_card_and_callout_builders_are_registered(self) -> None:
        """The segmenter dispatches ``card`` and ``callout`` tokens."""
        from amail_md.core.services.segmenter.registry import BUILDER_REGISTRY

        assert BUILDER_REGISTRY["card"] is build_card
        assert BUILDER_REGISTRY["callout"] is build_callout

    def test_card_and_callout_nodes_are_registered(self) -> None:
        """The MJML registry dispatches Card and Callout models."""
        from amail_md.infrastructure.adapters.mjml.registry import RENDER_REGISTRY

        assert RENDER_REGISTRY[Card] is render_card
        assert RENDER_REGISTRY[Callout] is render_callout


class TestCardMjmlNode:
    """A Card renders as a themed section-level surface."""

    def test_render_card_section_uses_theme_surface(self) -> None:
        """The section carries surface, border, radius and card padding."""
        card = Card(children=[Paragraph(text="Body")])

        result = render_card(card)

        assert result == (
            '<mj-section background-color="#FFFFFF" '
            'border="1px solid #E5E7EB" border-radius="12px" padding="24px">'
            "<mj-column><mj-text><p>Body</p></mj-text></mj-column>"
            "</mj-section>"
        )

    def test_render_card_uses_card_padding_not_content_padding(self) -> None:
        """A card takes card_padding so it never doubles content_padding."""
        card = Card(children=[Paragraph(text="Body")])

        with use_theme(Theme(content_padding="32px", card_padding="18px")):
            result = render_card(card)

        assert 'padding="18px"' in result
        assert 'padding="32px"' not in result

    def test_render_card_uses_custom_theme_tokens(self) -> None:
        """A custom theme overrides surface, border, radius and padding."""
        card = Card(children=[Paragraph(text="Body")])

        with use_theme(
            Theme(
                surface_color="#101010",
                border_color="#202020",
                content_radius="8px",
                card_padding="20px",
            )
        ):
            result = render_card(card)

        assert 'background-color="#101010"' in result
        assert 'border="1px solid #202020"' in result
        assert 'border-radius="8px"' in result
        assert 'padding="20px"' in result

    def test_render_card_renders_real_child_nodes(self) -> None:
        """Children render through the shared registry, not as reprs."""
        card = Card(
            children=[
                Heading(level=2, text="Title"),
                Paragraph(text="Body"),
                Button(href="https://example.com", text="Go"),
            ]
        )

        result = render_card(card)

        assert "<mj-text><p>Body</p></mj-text>" in result
        assert "<mj-button " in result
        assert ">Go</mj-button>" in result
        assert "Paragraph(text=" not in result

    def test_render_card_raises_for_unregistered_child(self) -> None:
        """An unregistered child type is a hard rendering error."""
        card = Card(children=[_UnknownElement()])

        with pytest.raises(NotImplementedError):
            render_card(card)


class TestCalloutMjmlNode:
    """A Callout renders a tinted, left-accented section per variant."""

    def test_render_callout_default_variant_is_info_section(self) -> None:
        """A default callout uses the neutral info background and theme accent."""
        callout = Callout(children=[Paragraph(text="Body")])

        result = render_callout(callout)

        assert result == (
            '<mj-section background-color="#F8FAFC" '
            'border-left="4px solid #0F766E" padding="32px">'
            "<mj-column><mj-text><p>Body</p></mj-text></mj-column>"
            "</mj-section>"
        )

    def test_render_callout_info_border_uses_theme_accent(self) -> None:
        """The info variant's left border is the document accent, not fixed blue."""
        callout = Callout(children=[Paragraph(text="Body")], variant="info")

        with use_theme(Theme(accent_color="#1D4ED8")):
            result = render_callout(callout)

        assert 'background-color="#F8FAFC"' in result
        assert 'border-left="4px solid #1D4ED8"' in result
        assert "#2563EB" not in result

    @pytest.mark.parametrize(
        ("variant", "background", "accent"), SEMANTIC_CALLOUT_PALETTES
    )
    def test_render_callout_variant_palette(
        self, variant: str, background: str, accent: str
    ) -> None:
        """Each semantic variant keeps its fixed background and accent."""
        callout = Callout(children=[Paragraph(text="Body")], variant=variant)

        result = render_callout(callout)

        assert f'background-color="{background}"' in result
        assert f'border-left="4px solid {accent}"' in result

    def test_render_callout_uses_theme_content_padding(self) -> None:
        """The content padding token controls the callout section padding."""
        callout = Callout(children=[Paragraph(text="Body")])

        with use_theme(Theme(content_padding="20px")):
            result = render_callout(callout)

        assert 'padding="20px"' in result

    def test_render_callout_renders_real_child_nodes(self) -> None:
        """Callout children render through the shared registry."""
        callout = Callout(
            children=[
                Paragraph(text="Watch out."),
                Button(href="https://example.com", text="Review"),
            ],
            variant="warning",
        )

        result = render_callout(callout)

        assert "<mj-text><p>Watch out.</p></mj-text>" in result
        assert ">Review</mj-button>" in result
        assert "Paragraph(text=" not in result

    def test_render_callout_raises_for_unregistered_child(self) -> None:
        """An unregistered child type is a hard rendering error."""
        callout = Callout(children=[_UnknownElement()])

        with pytest.raises(NotImplementedError):
            render_callout(callout)


class TestPlaintextContainers:
    """Card flattens its children; Callout prefixes a label line."""

    def test_card_joins_children_as_blocks_without_wrapper(self) -> None:
        """A card contributes its children separated by one blank line."""
        card = Card(children=[Paragraph(text="First"), Paragraph(text="Second")])

        assert render_plaintext([card]) == "First\n\nSecond\n"

    def test_card_renders_heading_and_paragraph_in_order(self) -> None:
        """Card children keep their own plaintext rendering and order."""
        card = Card(children=[Heading(level=2, text="Title"), Paragraph(text="Body")])

        assert render_plaintext([card]) == "Title\n\nBody\n"

    def test_callout_defaults_to_info_label(self) -> None:
        """A default callout prefixes ``[INFO]`` and one blank line."""
        callout = Callout(children=[Paragraph(text="Body")])

        assert render_plaintext([callout]) == "[INFO]\n\nBody\n"

    @pytest.mark.parametrize(
        ("variant", "label"),
        [
            ("info", "[INFO]"),
            ("success", "[SUCCESS]"),
            ("warning", "[WARNING]"),
            ("error", "[ERROR]"),
        ],
    )
    def test_callout_variant_label(self, variant: str, label: str) -> None:
        """Each variant maps to its uppercase bracket label."""
        callout = Callout(children=[Paragraph(text="Body")], variant=variant)

        assert render_plaintext([callout]) == f"{label}\n\nBody\n"

    def test_callout_joins_multi_block_body_with_blank_line(self) -> None:
        """A multi-block callout keeps one blank line between its blocks."""
        callout = Callout(
            children=[Paragraph(text="First"), Paragraph(text="Second")],
            variant="warning",
        )

        assert render_plaintext([callout]) == "[WARNING]\n\nFirst\n\nSecond\n"


class TestContainerLinterRecursion:
    """The linter walks container children exactly once."""

    def test_relative_link_inside_card_is_reported_once(self) -> None:
        """A relative Link child of a Card produces one finding."""
        card = Card(children=[Link(href="/relative", text="Bad")])

        errors = Linter().run([card])

        assert [error.code for error in errors] == ["LINK_RELATIVE_URL"]
        assert errors[0].message == "Link 'Bad' uses relative URL: /relative"

    def test_relative_button_inside_callout_is_reported_once(self) -> None:
        """A relative Button child of a Callout produces one finding."""
        callout = Callout(children=[Button(href="/relative", text="Go")])

        errors = Linter().run([callout])

        assert [error.code for error in errors] == ["BUTTON_RELATIVE_URL"]
        assert errors[0].message == "Button 'Go' uses relative URL: /relative"

    def test_verify_markdown_card_nested_link_uses_authored_line(self) -> None:
        """A nested link is linted at its body line, not the card opener."""
        source = "::: card\nText [](/x) after\n:::\n"

        errors = verify_markdown(source)

        by_code = {error.code: error for error in errors}
        assert by_code["LINK_EMPTY_TEXT"].line == 2

    def test_verify_markdown_callout_nested_image_is_not_duplicated(self) -> None:
        """A nested relative image is reported once, never per recursion."""
        source = "::: callout\n![a](/cat.png)\n:::\n"

        errors = verify_markdown(source)

        assert [error.code for error in errors] == ["IMAGE_RELATIVE_URL"]


class TestContainerEndToEnd:
    """Card and callout reach the compiled HTML and plaintext without markers."""

    def test_markdown_to_email_renders_card_and_callout(self) -> None:
        """Children render once, the callout is tinted and no marker leaks."""
        source = (
            "::: card\n"
            "### Card title\n"
            "Card body.\n"
            ":::\n"
            "\n"
            "::: callout warning\n"
            "**Watch out.** Never share it.\n"
            ":::\n"
        )

        result = markdown_to_email(source)
        html = result["html"]
        text = result["text"]

        assert html.count("Card title") == 1
        assert html.count("Card body.") == 1
        assert html.count("Watch out.") == 1
        assert "#FFFBEB" in html
        assert "border-left:4px solid #B45309" in html
        assert ":::" not in html
        assert "Card title\n\nCard body." in text
        assert "[WARNING]\n\nWatch out. Never share it." in text
        assert ":::" not in text
        assert result["warnings"] == []

    def test_markdown_to_email_card_renders_heading_and_list(self) -> None:
        """A card body with a heading and a list renders both as real content."""
        source = "::: card\n" "## Features\n" "\n" "- Fast\n" "- Safe\n" ":::\n"

        result = markdown_to_email(source)

        assert result["html"].count("Features") == 1
        assert result["html"].count("Fast") == 1
        assert result["text"] == "Features\n\n- Fast\n- Safe\n"
        assert ":::" not in result["html"]
