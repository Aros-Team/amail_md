"""
Tests for the ``rating`` data component.

These tests pin the contract in ``docs/planning/contracts.md`` and
``docs/email-structure.md``: the model, the builder value validation, the
accessible themed stars, the plaintext glyph line, the linter leaf behavior and
the end-to-end pipeline.

Test naming: ``test_<unit>_<behavior>_<condition>``.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

import pytest

from amail_md import markdown_to_email, verify_markdown
from amail_md.core.models.email_structure.base import EmailStructure
from amail_md.core.models.email_structure.rating import Rating
from amail_md.core.models.theme import Theme
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.linter.engine import Linter, iter_elements
from amail_md.core.services.plaintext import render_plaintext
from amail_md.core.services.segmenter.builders.rating import build_rating
from amail_md.core.services.segmenter.registry import BUILDER_REGISTRY
from amail_md.infrastructure.adapters.mjml.nodes.rating import render_rating
from amail_md.infrastructure.adapters.mjml.registry import RENDER_REGISTRY
from amail_md.infrastructure.adapters.mjml.theme_context import use_theme
from amail_md.infrastructure.adapters.parser import get_parser


def _parse(source: str) -> GenericToken:
    """Parse ``source`` and return its single directive token."""
    return get_parser().parse(source)[0]


class TestRatingModel:
    """The Rating model stores the authored integer."""

    def test_rating_inherits_from_email_structure(self) -> None:
        """Rating is a real EmailStructure node."""
        assert issubclass(Rating, EmailStructure)

    def test_rating_stores_the_value(self) -> None:
        """Rating.value is the authored score, never defaulted."""
        assert Rating(value=4).value == 4


class TestRatingBuilder:
    """``rating`` tokens become Rating values in the 1..5 range."""

    def test_build_rating_returns_rating_with_stamped_position(self) -> None:
        """A rating token yields a Rating at the directive line and column."""
        token = _parse("::: rating 4\n:::\n")

        rating = build_rating(token)

        assert isinstance(rating, Rating)
        assert rating.value == 4
        assert (rating.line, rating.column) == (1, 1)

    @pytest.mark.parametrize("value", [1, 2, 3, 4, 5])
    def test_build_rating_accepts_every_value_in_range(self, value: int) -> None:
        """Every authored value from 1 to 5 reaches the model."""
        token = _parse(f"::: rating {value}\n:::\n")

        assert build_rating(token).value == value

    @pytest.mark.parametrize("value", ["0", "6", "four", ""])
    def test_build_rating_rejects_invalid_values(self, value: str) -> None:
        """A synthetic invalid value is a hard builder error."""
        token = GenericToken(type="rating", attrs={"value": value})

        with pytest.raises(ValueError, match="rating"):
            build_rating(token)

    def test_build_rating_rejects_a_missing_value(self) -> None:
        """A token without a value attribute is a hard builder error."""
        token = GenericToken(type="rating")

        with pytest.raises(ValueError, match="rating"):
            build_rating(token)

    def test_rating_builder_is_registered(self) -> None:
        """The segmenter dispatches ``rating`` tokens to build_rating."""
        assert BUILDER_REGISTRY["rating"] is build_rating


class TestRatingMjmlNode:
    """A Rating renders accessible Unicode stars inside ``mj-text``."""

    def test_render_rating_emits_filled_and_empty_stars(self) -> None:
        """Four filled stars and one empty star are emitted for a 4 rating."""
        rating = Rating(value=4)

        result = render_rating(rating)

        assert result == (
            '<mj-text><span role="img" aria-label="4 out of 5">'
            '<span style="color:#0F766E;font-size:20px;letter-spacing:2px;">'
            "★★★★</span>"
            '<span style="color:#6B7280;font-size:20px;letter-spacing:2px;">'
            "☆</span></span> "
            '<span style="color:#6B7280;font-size:13px;">'
            "4 out of 5</span></mj-text>"
        )

    @pytest.mark.parametrize("value", [1, 2, 3, 4, 5])
    def test_render_rating_star_counts(self, value: int) -> None:
        """Every rating renders five glyphs: ``value`` filled then empty."""
        result = render_rating(Rating(value=value))

        assert result.count("★") == value
        assert result.count("☆") == 5 - value
        assert f'aria-label="{value} out of 5"' in result

    def test_render_rating_uses_custom_theme_colors(self) -> None:
        """Filled stars use the accent and empty stars the muted color."""
        with use_theme(Theme(accent_color="#FF0000", muted_color="#00FF00")):
            result = render_rating(Rating(value=3))

        assert "color:#FF0000;font-size:20px" in result
        assert "color:#00FF00;font-size:20px" in result

    def test_render_rating_uses_no_images_or_svg(self) -> None:
        """Stars are text glyphs, never images or SVG."""
        result = render_rating(Rating(value=3))

        assert "<img" not in result
        assert "<svg" not in result

    def test_rating_node_is_registered(self) -> None:
        """The MJML registry dispatches the Rating model."""
        assert RENDER_REGISTRY[Rating] is render_rating


class TestRatingPlaintext:
    """Rating degrades to five glyphs plus the numeric score."""

    def test_render_rating_plaintext(self) -> None:
        """A 4 rating renders ``★★★★☆ (4/5)``."""
        assert render_plaintext([Rating(value=4)]) == "★★★★☆ (4/5)\n"

    @pytest.mark.parametrize(
        ("value", "line"),
        [
            (1, "★☆☆☆☆ (1/5)"),
            (5, "★★★★★ (5/5)"),
        ],
    )
    def test_render_rating_plaintext_bounds(self, value: int, line: str) -> None:
        """The first and last scores render the right glyph sequence."""
        assert render_plaintext([Rating(value=value)]) == f"{line}\n"


class TestRatingLinter:
    """Rating is a linter leaf with no nested EmailStructure children."""

    def test_linter_yields_rating_without_recursing(self) -> None:
        """iter_elements returns the Rating element itself and nothing else."""
        rating = Rating(value=4)

        assert list(iter_elements([rating])) == [rating]
        assert Linter().run([rating]) == []

    def test_verify_markdown_rating_has_no_findings(self) -> None:
        """A valid rating block is lint-clean."""
        assert verify_markdown("::: rating 4\n:::\n") == []


class TestRatingEndToEnd:
    """Rating reaches the compiled HTML and plaintext without markers."""

    def test_markdown_to_email_renders_rating(self) -> None:
        """The pipeline emits accessible stars and never leaks ``:::``."""
        result = markdown_to_email("::: rating 4\n:::\n")

        html = result["html"]
        assert 'aria-label="4 out of 5"' in html
        assert "★★★★" in html
        assert "☆" in html
        assert "4 out of 5" in html
        assert ":::" not in html
        assert result["text"] == "★★★★☆ (4/5)\n"
        assert ":::" not in result["text"]
        assert result["warnings"] == []
