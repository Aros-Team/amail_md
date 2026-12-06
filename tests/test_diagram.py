"""
Diagram rendering tests: fenced ``mermaid`` flowcharts as email-safe HTML.

Covers ADR-017: the supported Mermaid subset, the ``flowchart TD``/``LR`` table
grid, decision branches rendered as a grid, the deterministic edge-list fallback
for cycles/merges/multiple roots, the plain code fallback for unsupported input
and the plaintext edge lines.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange -> Act -> Assert.
"""

# ruff: noqa: RUF001 — assertions compare intentional Unicode diagram glyphs.

from __future__ import annotations

import pytest

from amail_md import markdown_to_email
from amail_md.core.models.email_structure.code import Code
from amail_md.core.models.email_structure.diagram import Diagram
from amail_md.core.services.diagram import (
    DiagramError,
    diagram_to_text,
    parse_diagram,
    render_diagram_html,
)
from amail_md.core.services.plaintext import render_plaintext
from amail_md.core.services.segmenter.engine import segment
from amail_md.infrastructure.adapters.comrak_parser import ComrakParser

_FORBIDDEN = ("<img", "<svg", "<script", "<style", "<math", "<object", "data:")


def _segment(source: str) -> list[object]:
    """Parse ``source`` with comrak and run the segmenter."""
    return list(segment(ComrakParser().parse(source)))


def _assert_email_safe(html: str) -> None:
    """Assert the rendered diagram never emits a banned construct."""
    lowered = html.lower()
    for forbidden in _FORBIDDEN:
        assert forbidden not in lowered


class TestParser:
    """The Mermaid subset parser exposes direction, nodes and edges."""

    def test_parse_reads_direction_and_header(self) -> None:
        """``flowchart LR`` sets the direction to ``LR``."""
        graph = parse_diagram("flowchart LR\n  A --> B")

        assert graph.direction == "LR"

    def test_parse_reads_node_ids_and_labels(self) -> None:
        """Declared process and decision nodes keep their ids and labels."""
        graph = parse_diagram("flowchart TD\n  A[Start] --> B{OK?}")

        assert [node.id for node in graph.nodes] == ["A", "B"]
        assert [node.label for node in graph.nodes] == ["Start", "OK?"]
        assert [node.decision for node in graph.nodes] == [False, True]

    def test_parse_reads_edge_connector_and_label(self) -> None:
        """An edge keeps its connector and pipe-delimited label."""
        graph = parse_diagram("flowchart TD\n  A -->|Yes| B")

        edge = graph.edges[0]
        assert (edge.source, edge.target) == ("A", "B")
        assert edge.connector == "-->"
        assert edge.label == "Yes"

    def test_parse_splits_inline_chain_into_edges(self) -> None:
        """``A --> B --> C`` on one line produces two edges."""
        graph = parse_diagram("flowchart TD\n  A --> B --> C")

        assert [(edge.source, edge.target) for edge in graph.edges] == [
            ("A", "B"),
            ("B", "C"),
        ]

    def test_parse_bare_node_uses_id_as_label(self) -> None:
        """A node referenced only by id uses the id as its label."""
        graph = parse_diagram("flowchart TD\n  A --> B")

        assert [node.label for node in graph.nodes] == ["A", "B"]

    def test_parse_invalid_header_raises(self) -> None:
        """An unsupported header is a parse error."""
        with pytest.raises(DiagramError):
            parse_diagram("graph TD\n  A --> B")

    def test_parse_unsupported_construct_raises(self) -> None:
        """``subgraph`` is outside the subset and is a parse error."""
        with pytest.raises(DiagramError):
            parse_diagram("flowchart TD\n  subgraph one\n  A --> B")

    def test_parse_quoted_html_label_raises(self) -> None:
        """A quoted HTML label is not part of the supported subset."""
        with pytest.raises(DiagramError):
            parse_diagram('flowchart TD\n  A["<b>x</b>"] --> B')


class TestTreeHtml:
    """Tree-shaped graphs render a role=presentation table with glyph arrows."""

    def test_td_chain_renders_boxes_and_down_arrows(self) -> None:
        """A top-to-bottom chain renders three boxes and two ``↓`` arrows."""
        html = render_diagram_html(
            "flowchart TD\n  A[Start] --> B[Middle]\n  B --> C[End]"
        )

        assert html.startswith('<table role="presentation"')
        assert html.count("↓") == 2
        assert "→" not in html
        assert html.count("Start") == 1
        assert html.count("Middle") == 1
        assert html.count("End") == 1
        _assert_email_safe(html)

    def test_lr_chain_renders_boxes_and_right_arrows(self) -> None:
        """A left-to-right chain renders three boxes and two ``→`` arrows."""
        html = render_diagram_html("flowchart LR\n  A --> B --> C")

        assert html.startswith('<table role="presentation"')
        assert html.count("→") == 2
        assert "↓" not in html
        assert ">A</td>" in html
        assert ">B</td>" in html
        assert ">C</td>" in html
        _assert_email_safe(html)

    def test_branch_renders_decision_and_edge_labels(self) -> None:
        """A decision keeps ``◇`` and its labelled arrows in one grid."""
        html = render_diagram_html(
            "flowchart TD\n"
            "  A[Start] --> B{OK?}\n"
            "  B -->|Yes| C[Go]\n"
            "  B -->|No| D[Stop]"
        )

        assert "◇ OK?" in html
        assert "Yes ↓" in html
        assert "No ↓" in html
        assert html.count("↓") == 3
        assert ">Go</td>" in html
        assert ">Stop</td>" in html
        # Both branches share one row: no arrow sits between their boxes.
        assert "↓" not in html[html.index("Go") : html.index("Stop")]

    def test_inline_node_definitions_render(self) -> None:
        """A whole branch defined on one source line renders correctly."""
        html = render_diagram_html("flowchart TD\n  A[Start] --> B{OK?}")

        assert ">Start</td>" in html
        assert "◇ OK?</td>" in html
        assert html.count("↓") == 1

    def test_labels_are_html_escaped(self) -> None:
        """A label with angle brackets is escaped, never passed through."""
        html = render_diagram_html("flowchart TD\n  A[<b>x</b>] --> B")

        assert "&lt;b&gt;x&lt;/b&gt;" in html
        assert "<b>" not in html
        _assert_email_safe(html)


class TestEdgeListFallback:
    """Non-tree graphs degrade to a deterministic edge-list table."""

    def test_cycle_renders_edge_list_table(self) -> None:
        """A cycle cannot be a tree and renders one row per edge."""
        html = render_diagram_html("flowchart TD\n  A --> B\n  B --> A")

        assert '<table role="presentation"' in html
        assert "↓" not in html
        assert "→" in html
        assert ">A</td>" in html
        assert ">B</td>" in html
        _assert_email_safe(html)

    def test_merge_renders_edge_list_table(self) -> None:
        """A node with two incoming edges renders the edge-list layout."""
        html = render_diagram_html("flowchart TD\n  A --> C\n  B --> C")

        assert '<table role="presentation"' in html
        assert "↓" not in html
        assert html.count("→") == 2
        _assert_email_safe(html)

    def test_multiple_roots_render_edge_list_table(self) -> None:
        """Two roots are not a single tree and render the edge-list layout."""
        html = render_diagram_html("flowchart TD\n  A --> B\n  C --> D")

        assert '<table role="presentation"' in html
        assert "↓" not in html
        assert html.count("→") == 2
        _assert_email_safe(html)


class TestPlaintext:
    """Diagrams degrade to one readable line per edge."""

    def test_chain_renders_one_line_per_edge(self) -> None:
        """A chain renders ``From → To`` in source order."""
        text = diagram_to_text("flowchart TD\n  A[Start] --> B[Middle]\n  B --> C[End]")

        assert text == "Start → Middle\nMiddle → End"

    def test_edge_labels_append_in_parentheses(self) -> None:
        """A labelled branch appends `` (label)`` to the edge line."""
        text = diagram_to_text(
            "flowchart LR\n"
            "  A[Pedido] --> B{¿Pagado?}\n"
            "  B -->|Sí| C[Enviar]\n"
            "  B -->|No| D[Recordar]"
        )

        assert text == (
            "Pedido → ¿Pagado?\n" "¿Pagado? → Enviar (Sí)\n" "¿Pagado? → Recordar (No)"
        )

    def test_plain_connector_uses_em_dash(self) -> None:
        """``---`` renders as an em dash, not an arrow."""
        assert diagram_to_text("flowchart TD\n  A --- B") == "A — B"

    def test_isolated_node_renders_its_label(self) -> None:
        """A node with no edges renders its label on its own line."""
        text = diagram_to_text("flowchart TD\n  A[Start] --> B\n  C[Orphan]")

        assert text == "Start → B\nOrphan"


class TestFenceDispatch:
    """The segmenter dispatches ``mermaid`` fences before the generic code builder."""

    def test_mermaid_fence_becomes_diagram(self) -> None:
        """A valid ``mermaid`` fence becomes a Diagram with its source."""
        elements = _segment("```mermaid\nflowchart TD\n  A --> B\n```")

        assert len(elements) == 1
        assert type(elements[0]) is Diagram
        assert "flowchart TD" in elements[0].source
        assert elements[0].line == 1

    def test_mermaid_info_is_case_insensitive(self) -> None:
        """The info string comparison ignores case and surrounding whitespace."""
        elements = _segment("``` MERMAID \nflowchart LR\n  A --> B\n```")

        assert type(elements[0]) is Diagram

    def test_invalid_mermaid_falls_back_to_code_without_language(self) -> None:
        """Unsupported Mermaid becomes a plain Code block with no language."""
        elements = _segment("```mermaid\nflowchart XY\n  A --> B\n```")

        assert len(elements) == 1
        assert type(elements[0]) is Code
        assert elements[0].language is None
        assert "flowchart XY" in elements[0].code

    def test_non_mermaid_fence_stays_code(self) -> None:
        """A regular fenced block keeps its language and Code element."""
        elements = _segment("```python\nprint(1)\n```")

        assert type(elements[0]) is Code
        assert elements[0].language == "python"


class TestEndToEnd:
    """``markdown_to_email`` renders diagrams to HTML and readable plaintext."""

    def test_diagram_reaches_html_and_text(self) -> None:
        """Compiled HTML carries tables/glyphs; text carries the edge line."""
        result = markdown_to_email("```mermaid\nflowchart LR\n  A --> B\n```")

        assert "<table" in result["html"]
        assert "→" in result["html"]
        assert "<img" not in result["html"]
        assert "<svg" not in result["html"]
        assert result["text"] == "A → B\n"

    def test_labelled_branch_reaches_html_and_text(self) -> None:
        """Labels land next to the HTML arrow and in the plaintext edge."""
        result = markdown_to_email(
            "```mermaid\n"
            "flowchart TD\n"
            "  A[Start] --> B{OK?}\n"
            "  B -->|Yes| C[Go]\n"
            "  B -->|No| D[Stop]\n"
            "```"
        )

        assert "◇ OK?" in result["html"]
        assert "Yes ↓" in result["html"]
        assert "No ↓" in result["html"]
        assert result["text"] == ("Start → OK?\nOK? → Go (Yes)\nOK? → Stop (No)\n")

    def test_invalid_mermaid_falls_back_without_warning(self) -> None:
        """Invalid Mermaid renders as code and adds no lint/highlight warning."""
        result = markdown_to_email("```mermaid\nflowchart XY\n  A --> B\n```")

        assert "flowchart XY" in result["html"]
        assert result["warnings"] == []
        assert "flowchart XY" in result["text"]

    def test_diagram_output_is_deterministic(self) -> None:
        """Two identical renders produce byte-identical HTML and text."""
        source = "```mermaid\nflowchart TD\n  A[Start] --> B[End]\n```"

        first = markdown_to_email(source)
        second = markdown_to_email(source)

        assert first["html"] == second["html"]
        assert first["text"] == second["text"]

    def test_plaintext_renderer_never_leaks_mermaid_syntax(self) -> None:
        """A Diagram element renders edge lines, not the fence source."""
        text = render_plaintext([Diagram(source="flowchart TD\n  A[Start] --> B[End]")])

        assert text == "Start → End\n"
        assert "flowchart" not in text
        assert "-->" not in text
