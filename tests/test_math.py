"""
Math rendering tests: inline ``$...$`` and display ``$$...$$``.

Covers ADR-017: the supported TeX subset, the email-safe HTML wrapper, display
block detection, plaintext degradation and the no-image/no-script guarantee.
Math is rendered from source TeX, never from images, SVG, MathML or scripts.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

# ruff: noqa: RUF001 — assertions compare intentional Unicode math glyphs.

from __future__ import annotations

from amail_md import markdown_to_email
from amail_md.core.models.email_structure.heading import Heading
from amail_md.core.models.email_structure.math import MathBlock
from amail_md.core.models.email_structure.paragraph import Paragraph
from amail_md.core.services.math import math_to_text, render_math_html
from amail_md.core.services.plaintext import render_plaintext
from amail_md.core.services.plaintext.inline import html_to_text
from amail_md.core.services.segmenter.engine import segment
from amail_md.infrastructure.adapters.comrak_parser import ComrakParser


def _segment(source: str) -> list[object]:
    """Parse ``source`` with comrak and run the segmenter."""
    return list(segment(ComrakParser().parse(source)))


class TestSupSub:
    """Superscripts and subscripts render with ``sup``/``sub`` tags."""

    def test_superscript_single_char_renders_sup(self) -> None:
        """``x^2`` becomes ``x<sup>2</sup>`` inside the math wrapper."""
        html = render_math_html("x^2")

        assert html == (
            '<span class="math" role="math" data-tex="x^2">x<sup>2</sup></span>'
        )

    def test_superscript_group_renders_group_content(self) -> None:
        """``x^{2n}`` puts the whole group inside one ``sup``."""
        html = render_math_html("x^{2n}")

        assert html == (
            '<span class="math" role="math" data-tex="x^{2n}">x<sup>2n</sup></span>'
        )

    def test_subscript_single_char_renders_sub(self) -> None:
        """``x_i`` becomes ``x<sub>i</sub>``."""
        html = render_math_html("x_i")

        assert html == (
            '<span class="math" role="math" data-tex="x_i">x<sub>i</sub></span>'
        )

    def test_subscript_group_renders_group_content(self) -> None:
        """``x_{i+1}`` puts the whole group inside one ``sub``."""
        html = render_math_html("x_{i+1}")

        assert html == (
            '<span class="math" role="math" data-tex="x_{i+1}">'
            "x<sub>i+1</sub></span>"
        )

    def test_sup_inside_fraction_keeps_nesting(self) -> None:
        """Scripts nested in a fraction are still rendered as ``sup``/``sub``."""
        html = render_math_html(r"\frac{x^{2}}{y_{i+1}}")

        assert "<sup>2</sup>" in html
        assert "<sub>i+1</sub>" in html
        assert '<table role="presentation"' in html


class TestFractionsAndRoots:
    """Fractions use a nested table; square roots use ``√`` and an overline."""

    def test_fraction_renders_nested_table(self) -> None:
        r"""``\frac{a}{b}`` renders a presentation table with a rule."""
        html = render_math_html(r"\frac{a}{b}")

        assert html == (
            '<span class="math" role="math" data-tex="\\frac{a}{b}">'
            '<table role="presentation" style="display:inline-table;'
            'vertical-align:middle;border-collapse:collapse;margin:0 1px">'
            '<tbody><tr><td style="border-bottom:1px solid #000;'
            'text-align:center;padding:0 3px">a</td></tr>'
            '<tr><td style="text-align:center;padding:0 3px">b</td></tr>'
            "</tbody></table></span>"
        )

    def test_sqrt_renders_unicode_radical_with_overline(self) -> None:
        r"""``\sqrt{x}`` renders ``√`` plus an overline span."""
        html = render_math_html(r"\sqrt{x}")

        assert html == (
            '<span class="math" role="math" data-tex="\\sqrt{x}">'
            '√<span style="text-decoration:overline">x</span></span>'
        )


class TestSymbols:
    """Greek letters, operators, aliases and arrows map to Unicode."""

    def test_greek_lowercase_and_uppercase_render_unicode(self) -> None:
        r"""``\alpha`` and ``\Sigma`` render the matching Greek characters."""
        html = render_math_html(r"\alpha + \beta \Sigma")

        assert ">α + β Σ<" in html

    def test_operators_render_unicode(self) -> None:
        """Every supported operator renders its Unicode glyph."""
        html = render_math_html(r"\times \pm \le \ge \ne \infty")

        assert ">× ± ≤ ≥ ≠ ∞<" in html

    def test_operator_aliases_render_unicode(self) -> None:
        r"""``\leq``, ``\geq`` and ``\neq`` are aliases of the base commands."""
        html = render_math_html(r"\leq \geq \neq")

        assert ">≤ ≥ ≠<" in html

    def test_arrows_render_unicode(self) -> None:
        """Every supported arrow renders its Unicode glyph."""
        html = render_math_html(
            r"\to \rightarrow \leftarrow \leftrightarrow "
            r"\Rightarrow \Leftarrow \uparrow \downarrow"
        )

        assert ">→ → ← ↔ ⇒ ⇐ ↑ ↓<" in html


class TestTextCommand:
    r"""``\text{...}`` preserves its content as escaped literal text."""

    def test_text_command_preserves_words(self) -> None:
        r"""``\text{per second}`` renders the literal words with the space."""
        html = render_math_html(r"\text{per second}")

        assert ">per second<" in html

    def test_text_command_escapes_html(self) -> None:
        r"""A ``\text`` payload is HTML-escaped, never passed through."""
        html = render_math_html(r"\text{<b>a & b</b>}")

        assert "&lt;b&gt;a &amp; b&lt;/b&gt;" in html
        assert "<b>" not in html


class TestInvalidInput:
    """Unknown commands render literally; broken TeX falls back to its source."""

    def test_unknown_command_renders_literally(self) -> None:
        r"""``\sum`` is not supported and renders as literal escaped source."""
        html = render_math_html(r"\sum x")

        assert ">\\sum x<" in html

    def test_unbalanced_braces_render_whole_source(self) -> None:
        """Broken TeX renders the escaped source inside the wrapper."""
        html = render_math_html("x^{2")

        assert html == ('<span class="math" role="math" data-tex="x^{2">x^{2</span>')

    def test_data_tex_escapes_quotes_and_ampersands(self) -> None:
        """``data-tex`` escapes ``&``, ``<``, ``>``, quotes and apostrophes."""
        html = render_math_html("a<b&\"c'd")

        assert 'data-tex="a&lt;b&amp;&quot;c&#x27;d"' in html
        assert "a&lt;b&amp;\"c'd" in html

    def test_math_output_never_contains_unsafe_tags(self) -> None:
        """Rendered TeX text never emits script, image, SVG or style tags."""
        malicious = [
            r"\text{<script>alert(1)</script>}",
            r"\frac{<img src=x>}{<svg>}",
            r"\sqrt{<style>}",
        ]

        for tex in malicious:
            html = render_math_html(tex)
            assert "<script" not in html
            assert "<img" not in html
            assert "<svg" not in html
            assert "<style" not in html

    def test_display_wrapper_uses_div_and_class(self) -> None:
        """Display math uses the documented block wrapper."""
        html = render_math_html("x^2", display=True)

        assert html == (
            '<div class="math math-display" role="math" data-tex="x^2">'
            "x<sup>2</sup></div>"
        )


class TestMathToText:
    """Plaintext math uses Unicode and readable linear notation."""

    def test_superscript_uses_unicode_when_mappable(self) -> None:
        """``x^2`` becomes ``x²``."""
        assert math_to_text("x^2") == "x²"

    def test_group_superscript_uses_unicode_when_mappable(self) -> None:
        """``x^{2n}`` becomes ``x²ⁿ``."""
        assert math_to_text("x^{2n}") == "x²ⁿ"

    def test_subscript_uses_unicode_when_mappable(self) -> None:
        """``x_i`` becomes ``xᵢ``."""
        assert math_to_text("x_i") == "xᵢ"

    def test_group_subscript_uses_unicode_when_mappable(self) -> None:
        """``x_{i+1}`` becomes ``xᵢ₊₁``."""
        assert math_to_text("x_{i+1}") == "xᵢ₊₁"

    def test_fraction_renders_slash_without_parentheses_for_atoms(self) -> None:
        r"""``\frac{a}{b}`` becomes ``a/b``."""
        assert math_to_text(r"\frac{a}{b}") == "a/b"

    def test_fraction_parenthesizes_compound_sides(self) -> None:
        r"""``\frac{a+1}{b-1}`` becomes ``(a+1)/(b-1)``."""
        assert math_to_text(r"\frac{a+1}{b-1}") == "(a+1)/(b-1)"

    def test_sqrt_renders_radical(self) -> None:
        r"""``\sqrt{x}`` becomes ``√x``."""
        assert math_to_text(r"\sqrt{x}") == "√x"

    def test_sqrt_parenthesizes_compound_radicand(self) -> None:
        r"""``\sqrt{x+1}`` becomes ``√(x+1)``."""
        assert math_to_text(r"\sqrt{x+1}") == "√(x+1)"

    def test_greek_and_operators_render_unicode(self) -> None:
        """Greek letters and operators use their Unicode characters."""
        assert math_to_text(r"\alpha \times \beta") == "α × β"

    def test_text_command_renders_verbatim(self) -> None:
        r"""``\text{...}`` renders its content without markup."""
        assert math_to_text(r"\text{per second}") == "per second"

    def test_broken_tex_returns_source(self) -> None:
        """Broken TeX degrades to its source instead of raising."""
        assert math_to_text("x^{2") == "x^{2"


class TestInlineIntegration:
    """Inline math joins paragraph and heading text as an HTML span."""

    def test_inline_math_in_paragraph_renders_span(self) -> None:
        """A paragraph keeps prose and renders the math wrapper in place."""
        elements = _segment("The area is $x^2$.")

        assert len(elements) == 1
        assert type(elements[0]) is Paragraph
        assert elements[0].text == (
            'The area is <span class="math" role="math" '
            'data-tex="x^2">x<sup>2</sup></span>.'
        )

    def test_inline_math_in_heading_renders_span(self) -> None:
        """A heading renders inline math without losing its level."""
        elements = _segment("# Energy $E = mc^2$")

        assert len(elements) == 1
        assert type(elements[0]) is Heading
        assert elements[0].level == 1
        assert elements[0].text == (
            'Energy <span class="math" role="math" '
            'data-tex="E = mc^2">E = mc<sup>2</sup></span>'
        )

    def test_math_in_code_span_stays_code(self) -> None:
        """A code span is never scanned for math."""
        elements = _segment("Run `$x^2$` now")

        assert elements[0].text == "Run <code>$x^2$</code> now"
        assert 'class="math"' not in elements[0].text

    def test_escaped_dollar_is_literal(self) -> None:
        r"""``\$5`` renders a literal dollar sign, never math."""
        elements = _segment(r"Price is \$5")

        assert elements[0].text == "Price is $5"
        assert 'class="math"' not in elements[0].text

    def test_escaped_math_delimiters_stay_literal(self) -> None:
        """Escaping both delimiters keeps the source visible as prose."""
        elements = _segment(r"a \$x^2\$ b")

        assert elements[0].text == "a $x^2$ b"
        assert 'class="math"' not in elements[0].text

    def test_currency_amounts_stay_literal(self) -> None:
        """``$5 and $10`` has no valid closing delimiter and stays prose."""
        elements = _segment("$5 and $10")

        assert elements[0].text == "$5 and $10"
        assert 'class="math"' not in elements[0].text

    def test_trailing_currency_stays_literal(self) -> None:
        """``Cost is $5.`` never opens math because no closing ``$`` exists."""
        elements = _segment("Cost is $5.")

        assert elements[0].text == "Cost is $5."

    def test_closing_dollar_before_digit_stays_literal(self) -> None:
        """A closing ``$`` followed by a digit is a currency guard."""
        elements = _segment("a $x$5 b")

        assert elements[0].text == "a $x$5 b"
        assert 'class="math"' not in elements[0].text

    def test_double_dollar_inside_prose_stays_literal(self) -> None:
        """A ``$$`` sequence sharing a paragraph with text is not math."""
        elements = _segment("a $$x^2$$ b")

        assert type(elements[0]) is Paragraph
        assert elements[0].text == "a $$x^2$$ b"
        assert 'class="math"' not in elements[0].text


class TestDisplaySegmentation:
    """A ``$$``-only paragraph becomes one MathBlock, never a Paragraph."""

    def test_multiline_display_becomes_math_block(self) -> None:
        """A multiline ``$$`` paragraph becomes one MathBlock."""
        elements = _segment("$$\nx^2\n$$")

        assert len(elements) == 1
        assert type(elements[0]) is MathBlock
        assert elements[0].tex == "x^2"

    def test_single_line_display_becomes_math_block(self) -> None:
        """A one-line ``$$x^2$$`` paragraph becomes a MathBlock."""
        elements = _segment("$$x^2$$")

        assert len(elements) == 1
        assert type(elements[0]) is MathBlock
        assert elements[0].tex == "x^2"

    def test_display_fraction_keeps_inner_tex(self) -> None:
        """``MathBlock.tex`` drops the delimiters and surrounding newlines."""
        elements = _segment("$$\n\\frac{a}{b}\n$$")

        assert type(elements[0]) is MathBlock
        assert elements[0].tex == r"\frac{a}{b}"

    def test_display_block_is_stamped_with_source_position(self) -> None:
        """A display block carries the paragraph's line and column."""
        elements = _segment("intro\n\n$$\nx^2\n$$")

        math_block = next(e for e in elements if isinstance(e, MathBlock))
        assert (math_block.line, math_block.column) == (3, 1)

    def test_mixed_dollar_paragraph_is_not_a_math_block(self) -> None:
        """A ``$$`` sequence with surrounding text stays one Paragraph."""
        elements = _segment("a $$x^2$$ b")

        assert type(elements[0]) is Paragraph

    def test_empty_dollar_block_stays_a_paragraph(self) -> None:
        """``$$$$`` is not a recognized display block."""
        elements = _segment("$$$$")

        assert type(elements[0]) is Paragraph


class TestEndToEnd:
    """``markdown_to_email`` renders math to HTML and readable plaintext."""

    def test_inline_math_reaches_html_and_text(self) -> None:
        """Compiled HTML carries the wrapper and plaintext carries ``x²``."""
        result = markdown_to_email("The area is $x^2$.")

        assert (
            '<span class="math" role="math" data-tex="x^2">'
            "x<sup>2</sup></span>" in result["html"]
        )
        assert result["text"] == "The area is x².\n"
        assert "<img" not in result["html"]
        assert "<svg" not in result["html"]

    def test_display_math_reaches_html_and_text(self) -> None:
        """A display block compiles to a wrapper/table and ``a/b`` text."""
        result = markdown_to_email("$$\n\\frac{a}{b}\n$$")

        assert 'class="math math-display"' in result["html"]
        assert "<table" in result["html"]
        assert result["text"] == "a/b\n"

    def test_broken_display_math_degrades_without_raising(self) -> None:
        """Broken display TeX still renders and keeps its escaped source."""
        result = markdown_to_email("$$\nx^{2\n$$")

        assert "x^{2" in result["html"]
        assert result["text"] == "x^{2\n"


class TestPlaintextIntegration:
    """The plaintext renderer recovers math from ``data-tex`` and ``tex``."""

    def test_math_span_recovers_readable_math(self) -> None:
        """``span.math`` uses ``data-tex``, not the rendered sup/sub markup."""
        text = html_to_text(
            '<span class="math" role="math" data-tex="x^2">x<sup>2</sup></span>'
        )

        assert text == "x²"

    def test_math_span_with_fraction_recovers_linear_form(self) -> None:
        """A fraction span renders as ``a/b`` in plaintext."""
        text = html_to_text(
            '<span class="math" role="math" data-tex="\\frac{a}{b}">'
            '<table role="presentation"><tbody><tr><td>a</td></tr>'
            "<tr><td>b</td></tr></tbody></table></span>"
        )

        assert text == "a/b"

    def test_math_block_renders_as_its_own_block(self) -> None:
        """``MathBlock`` renders readable math as one plaintext block."""
        text = render_plaintext([MathBlock(tex=r"\frac{a}{b}")])

        assert text == "a/b\n"
