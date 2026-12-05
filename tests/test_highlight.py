"""
Tests for optional Pygments syntax highlighting.

These tests cover the code highlighting policy from
``docs/planning/contracts.md``: inline styles only, a fixed light theme, a
language allowlist, and graceful fallback to plain ``<pre><code>`` with a
warning when Pygments is missing or the language is unknown.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

import pytest

import amail_md.infrastructure.adapters.highlight as highlight_module
from amail_md import markdown_to_email
from amail_md.core.models.email_structure.code import Code
from amail_md.core.services.linter.rules.code_block_unsupported import (
    check as check_code_language,
)
from amail_md.infrastructure.adapters.highlight import SUPPORTED_LANGUAGES, highlight
from amail_md.infrastructure.adapters.mjml.nodes.code import render_code


class TestHighlightAdapter:
    """Tests for the ``highlight`` helper and its fallbacks."""

    def test_highlight_python_uses_inline_styles_without_style_block(self) -> None:
        """A python block renders inline-colored spans and no ``<style>``."""
        html, warning = highlight("def foo():\n    return 42\n", "python")

        assert warning is None
        assert html is not None
        assert 'style="color:' in html
        assert "<style" not in html
        assert "<span" in html

    def test_highlight_unknown_language_falls_back_with_warning(self) -> None:
        """An allowlist miss returns no HTML and an unsupported warning."""
        html, warning = highlight("DISPLAY 1.", "cobol")

        assert html is None
        assert warning is not None
        assert warning.code == "CODE_HIGHLIGHT_UNSUPPORTED_LANGUAGE"
        assert "cobol" in warning.message

    def test_highlight_without_language_stays_plain_without_warning(self) -> None:
        """An unset language is not highlighted and is not a warning."""
        result = highlight("plain text", None)

        assert result == (None, None)

    def test_highlight_blank_language_stays_plain_without_warning(self) -> None:
        """A whitespace-only language behaves like an unset language."""
        result = highlight("plain text", "   ")

        assert result == (None, None)

    def test_highlight_missing_pygments_falls_back_with_warning(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """When Pygments is unavailable, highlighting degrades without raising."""
        monkeypatch.setattr(highlight_module, "_pygments_available", lambda: False)

        html, warning = highlight("x = 1", "python")

        assert html is None
        assert warning is not None
        assert warning.code == "CODE_HIGHLIGHT_UNAVAILABLE"

    def test_highlight_escapes_code_content(self) -> None:
        """Highlighted markup escapes raw HTML from the code content."""
        html, warning = highlight('x = "<script>"\n', "python")

        assert warning is None
        assert html is not None
        assert "<script>" not in html
        assert "&lt;script&gt;" in html


class TestCodeNodeRendering:
    """Tests for the Code MJML node fallback rendering."""

    def test_render_code_without_language_escapes_content(self) -> None:
        """A plain code block HTML-escapes raw tags instead of emitting them."""
        result = render_code(Code(code="<script>alert('x')</script>"))

        assert "<script>" not in result
        assert "&lt;script&gt;" in result


class TestMarkdownToEmailHighlighting:
    """Tests for highlighting reached through the public pipeline."""

    def test_markdown_to_email_highlights_python_fence(self) -> None:
        """A python fence produces inline-colored spans in the rendered HTML."""
        result = markdown_to_email("```python\nprint('hi')\n```\n")

        assert 'style="color:' in result["html"]
        assert result["warnings"] == []

    def test_markdown_to_email_unknown_language_reports_warning(self) -> None:
        """An unsupported language falls back to plain output plus a warning."""
        result = markdown_to_email("```cobol\nDISPLAY 'hi'.\n```\n")

        codes = {warning.code for warning in result["warnings"]}
        assert "CODE_HIGHLIGHT_UNSUPPORTED_LANGUAGE" in codes
        assert 'style="color:' not in result["html"]

    def test_markdown_to_email_missing_pygments_reports_warning(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A missing Pygments install yields a warning and no exception."""
        monkeypatch.setattr(highlight_module, "_pygments_available", lambda: False)

        result = markdown_to_email("```python\nx = 1\n```\n")

        codes = {warning.code for warning in result["warnings"]}
        assert "CODE_HIGHLIGHT_UNAVAILABLE" in codes

    def test_markdown_to_email_untyped_fence_stays_plain(self) -> None:
        """A fence without a language is neither highlighted nor warned."""
        result = markdown_to_email("```\nx = 1\n```\n")

        assert result["warnings"] == []
        assert 'style="color:' not in result["html"]


class TestLanguageAllowlistConsistency:
    """Highlighting and linting share one canonical language allowlist."""

    def test_canonical_allowlist_is_the_highlight_set(self) -> None:
        """``highlight.SUPPORTED_LANGUAGES`` is the shared canonical frozenset."""
        from amail_md.core.services import languages

        assert languages.SUPPORTED_LANGUAGES is SUPPORTED_LANGUAGES

    @pytest.mark.parametrize("language", sorted(SUPPORTED_LANGUAGES))
    def test_supported_languages_pass_linter_and_highlighter(
        self, language: str
    ) -> None:
        """Every allowlisted language is accepted by both subsystems."""
        element = Code(code="x", language=language)
        element.line = 1

        errors = check_code_language([element])
        assert errors == []

        html, warning = highlight("x", language)
        assert warning is None
        assert html is not None

    @pytest.mark.parametrize("language", ["text", "plaintext"])
    def test_plain_text_languages_are_rejected_by_both(self, language: str) -> None:
        """``text``/``plaintext`` are plain code, not highlight languages."""
        element = Code(code="x", language=language)
        element.line = 1

        errors = check_code_language([element])
        assert [error.code for error in errors] == ["CODE_BLOCK_UNSUPPORTED"]

        html, warning = highlight("x", language)
        assert html is None
        assert warning is not None
        assert warning.code == "CODE_HIGHLIGHT_UNSUPPORTED_LANGUAGE"
