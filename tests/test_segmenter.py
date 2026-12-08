"""
Segmenter inline HTML tests.

``Paragraph.text`` and ``Heading.text`` carry email-safe inline HTML, not raw
Markdown (ADR-012). These tests assert the segmenter serializes inline token
children into that HTML subset for the comrak parser.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

from __future__ import annotations

from amail_md import markdown_to_email
from amail_md.core.models.email_structure.callout import Callout
from amail_md.core.models.email_structure.card import Card
from amail_md.core.models.email_structure.chart import Chart
from amail_md.core.models.email_structure.code import Code
from amail_md.core.models.email_structure.columns import Columns
from amail_md.core.models.email_structure.kpis import Kpis
from amail_md.core.models.email_structure.list import List
from amail_md.core.models.email_structure.math import MathBlock
from amail_md.core.models.email_structure.paragraph import Paragraph
from amail_md.core.models.email_structure.rating import Rating
from amail_md.core.models.email_structure.sparkline import Sparkline
from amail_md.core.models.email_structure.steps import Steps
from amail_md.core.services.segmenter.engine import segment
from amail_md.infrastructure.adapters.comrak_parser import ComrakParser


def _segment(parser: object, source: str) -> list[object]:
    """Parse ``source`` with ``parser`` and run the segmenter."""
    return list(segment(parser.parse(source)))  # type: ignore[attr-defined]


class TestParagraphInlineHtml:
    """Paragraph.text is inline HTML, not raw Markdown."""

    def test_paragraph_strong_is_inline_html(self) -> None:
        """A paragraph with bold text stores ``<strong>``, not ``**``."""
        paragraph = _segment(ComrakParser(), "This is **bold** text")[0]

        assert paragraph.text == "This is <strong>bold</strong> text"
        assert "**bold**" not in paragraph.text

    def test_paragraph_emphasis_is_inline_html(self) -> None:
        """A paragraph with emphasis stores ``<em>``, not ``_``/``*``."""
        paragraph = _segment(ComrakParser(), "This is _italic_ text")[0]

        assert paragraph.text == "This is <em>italic</em> text"

    def test_paragraph_strikethrough_is_del_html(self) -> None:
        """GFM strikethrough stores ``<del>``, not ``~~``."""
        paragraph = _segment(ComrakParser(), "This is ~~gone~~ text")[0]

        assert paragraph.text == "This is <del>gone</del> text"
        assert "~~gone~~" not in paragraph.text

    def test_paragraph_code_span_is_code_html(self) -> None:
        """An inline code span stores ``<code>``, not backticks."""
        paragraph = _segment(ComrakParser(), "Run `code` now")[0]

        assert paragraph.text == "Run <code>code</code> now"

    def test_paragraph_nested_formatting_composes(self) -> None:
        """Nested strong/em composes in the stored inline HTML."""
        paragraph = _segment(ComrakParser(), "**a _b_ c**")[0]

        assert paragraph.text == "<strong>a <em>b</em> c</strong>"

    def test_paragraph_escapes_raw_html(self) -> None:
        """Raw HTML in a paragraph is escaped, not passed through."""
        paragraph = _segment(ComrakParser(), "<b>x</b> & y")[0]

        assert paragraph.text == "&lt;b&gt;x&lt;/b&gt; &amp; y"


class TestHeadingInlineHtml:
    """Heading.text is inline HTML, not raw Markdown."""

    def test_heading_strong_is_inline_html(self) -> None:
        """A heading with bold text stores ``<strong>``."""
        heading = _segment(ComrakParser(), "# Head **bold**")[0]

        assert heading.text == "Head <strong>bold</strong>"
        assert heading.level == 1

    def test_heading_code_span_is_code_html(self) -> None:
        """A heading with a code span stores ``<code>``."""
        heading = _segment(ComrakParser(), "## Use `make`")[0]

        assert heading.text == "Use <code>make</code>"
        assert heading.level == 2


class TestColumnsCellSegmentation:
    """A columns directive owns its cell children; none leak to the body."""

    def test_segment_columns_keeps_cell_children_inside_columns(self) -> None:
        """Two cells yield exactly one Columns element with nested paragraphs."""
        source = (
            "::: columns\n"
            "::: column\n"
            "Left\n"
            ":::\n"
            "::: column\n"
            "Right\n"
            ":::\n"
            ":::\n"
        )

        elements = _segment(ComrakParser(), source)

        assert len(elements) == 1
        columns = elements[0]
        assert isinstance(columns, Columns)
        assert len(columns.columns) == 2
        for cell in columns.columns:
            assert len(cell.children) == 1
            assert isinstance(cell.children[0], Paragraph)
        assert [cell.children[0].text for cell in columns.columns] == [
            "Left",
            "Right",
        ]


class TestCardCalloutSegmentation:
    """Card and callout own their block children; none leak to the body."""

    def test_segment_card_keeps_children_inside_the_card(self) -> None:
        """A card yields one Card wrapping heading and paragraph children."""
        source = "::: card\n### Title\n\nBody\n:::\n"

        elements = _segment(ComrakParser(), source)

        assert len(elements) == 1
        card = elements[0]
        assert isinstance(card, Card)
        assert (card.line, card.column) == (1, 1)
        assert [type(child).__name__ for child in card.children] == [
            "Heading",
            "Paragraph",
        ]
        assert card.children[0].text == "Title"
        assert card.children[0].line == 2
        assert card.children[1].text == "Body"
        assert card.children[1].line == 4

    def test_segment_callout_defaults_variant_and_keeps_children(self) -> None:
        """An unqualified callout yields one Callout with the info variant."""
        elements = _segment(ComrakParser(), "::: callout\nBody\n:::\n")

        assert len(elements) == 1
        callout = elements[0]
        assert isinstance(callout, Callout)
        assert callout.variant == "info"
        assert len(callout.children) == 1
        assert callout.children[0].text == "Body"
        assert callout.children[0].line == 2

    def test_segment_callout_preserves_authored_variant(self) -> None:
        """The authored callout variant reaches the Callout model."""
        elements = _segment(ComrakParser(), "::: callout success\nBody\n:::\n")

        callout = elements[0]
        assert isinstance(callout, Callout)
        assert callout.variant == "success"


class TestDisplayMathSegmentation:
    """A paragraph whose only content is ``$$...$$`` becomes a MathBlock."""

    def test_display_math_becomes_one_math_block(self) -> None:
        """A multiline display paragraph is a MathBlock, not a Paragraph."""
        elements = _segment(ComrakParser(), "$$\n\\frac{a}{b}\n$$")

        assert len(elements) == 1
        assert type(elements[0]) is MathBlock
        assert elements[0].tex == r"\frac{a}{b}"

    def test_mixed_dollar_paragraph_stays_a_paragraph(self) -> None:
        """A ``$$`` sequence shared with text is literal Markdown text."""
        elements = _segment(ComrakParser(), "a $$x^2$$ b")

        assert len(elements) == 1
        assert type(elements[0]) is Paragraph
        assert elements[0].text == "a $$x^2$$ b"


class TestMermaidFenceIsCode:
    """A ``mermaid`` fence is ordinary ``Code``, never a ``Diagram`` element."""

    def test_mermaid_fence_builds_code_with_language(self) -> None:
        """A ``mermaid`` fence keeps its language and body as a Code element."""
        elements = _segment(ComrakParser(), "```mermaid\nflowchart TD\n  A --> B\n```")

        assert len(elements) == 1
        assert type(elements[0]) is Code
        assert elements[0].language == "mermaid"
        assert elements[0].code == "flowchart TD\n  A --> B\n"

    def test_mermaid_fence_renders_plain_pre_code(self) -> None:
        """The rendered HTML is a plain ``<pre><code>``, not a diagram table."""
        result = markdown_to_email("```mermaid\nflowchart TD\n  A --> B\n```")

        assert "<pre><code" in result["html"]
        assert '<code class="mermaid">' in result["html"]
        assert '<table role="presentation"' not in result["html"]
        assert "↓" not in result["html"]
        assert "→" not in result["html"]

    def test_mermaid_fence_keeps_standard_unsupported_language_warnings(self) -> None:
        """Like any unknown language, ``mermaid`` warns about lint/highlight."""
        result = markdown_to_email("```mermaid\nflowchart TD\n  A --> B\n```")

        assert [warning.code for warning in result["warnings"]] == [
            "CODE_BLOCK_UNSUPPORTED",
            "CODE_HIGHLIGHT_UNSUPPORTED_LANGUAGE",
        ]

    def test_non_mermaid_fence_builds_code(self) -> None:
        """A non-mermaid fence keeps its language and Code element."""
        elements = _segment(ComrakParser(), "```python\nprint(1)\n```")

        assert type(elements[0]) is Code
        assert elements[0].language == "python"


class TestDataComponentSegmentation:
    """Atomic data directives keep their bodies out of the top level."""

    def test_kpis_body_list_does_not_leak_top_level(self) -> None:
        """A kpis token yields exactly one Kpis with its items inside."""
        elements = _segment(
            ComrakParser(), "::: kpis\n- Revenue: 1\n- Churn: 2%\n:::\n"
        )

        assert len(elements) == 1
        kpis = elements[0]
        assert isinstance(kpis, Kpis)
        assert [item.label for item in kpis.items] == ["Revenue", "Churn"]

    def test_steps_body_list_does_not_leak_top_level(self) -> None:
        """A steps token yields exactly one Steps with its items inside."""
        elements = _segment(ComrakParser(), "::: steps\n- [x] Done\n- [ ] Next\n:::\n")

        assert len(elements) == 1
        steps = elements[0]
        assert isinstance(steps, Steps)
        assert [item.state for item in steps.items] == ["done", "current"]

    def test_rating_is_one_leaf_element(self) -> None:
        """A rating token yields exactly one Rating."""
        elements = _segment(ComrakParser(), "::: rating 4\n:::\n")

        assert len(elements) == 1
        assert isinstance(elements[0], Rating)

    def test_invalid_kpis_body_falls_back_to_one_list(self) -> None:
        """An invalid kpis body still yields one List, never loose blocks."""
        elements = _segment(ComrakParser(), "::: kpis\n- Revenue 1\n:::\n")

        assert len(elements) == 1
        assert isinstance(elements[0], List)
        assert elements[0].items == ["Revenue 1"]

    def test_chart_body_list_does_not_leak_top_level(self) -> None:
        """A chart token yields exactly one Chart with its items inside."""
        elements = _segment(
            ComrakParser(), "::: chart\n- Groceries: 420\n- Dining: 260\n:::\n"
        )

        assert len(elements) == 1
        chart = elements[0]
        assert isinstance(chart, Chart)
        assert [item.label for item in chart.items] == ["Groceries", "Dining"]
        assert [item.value for item in chart.items] == [420.0, 260.0]

    def test_sparkline_body_list_does_not_leak_top_level(self) -> None:
        """A sparkline token yields exactly one Sparkline with its values inside."""
        elements = _segment(ComrakParser(), "::: sparkline\n- 12\n- 18\n:::\n")

        assert len(elements) == 1
        sparkline = elements[0]
        assert isinstance(sparkline, Sparkline)
        assert sparkline.values == [12.0, 18.0]

    def test_invalid_chart_body_falls_back_to_one_list(self) -> None:
        """An invalid chart body still yields one List, never loose blocks."""
        elements = _segment(ComrakParser(), "::: chart\n- Debt: -20\n:::\n")

        assert len(elements) == 1
        assert isinstance(elements[0], List)
        assert elements[0].items == ["Debt: -20"]

    def test_invalid_sparkline_body_falls_back_to_one_list(self) -> None:
        """An invalid sparkline body still yields one List, never loose blocks."""
        elements = _segment(ComrakParser(), "::: sparkline\n- high\n:::\n")

        assert len(elements) == 1
        assert isinstance(elements[0], List)
        assert elements[0].items == ["high"]
