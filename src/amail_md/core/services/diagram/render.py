# Copyright 2026 Aros Team
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
Render a parsed Mermaid flowchart to email-safe HTML and readable plaintext.

The HTML output uses only ``table``/``tbody``/``tr``/``td`` with inline styles
and the Unicode glyphs ``↓`` and ``→`` (ADR-017). It never emits an image, SVG,
script, style block, external reference or ``data:`` URI. A tree graph lays its
levels out as a grid so a branching decision shows its branches side by side; a
cycle, a merge or multiple roots fall back to a deterministic edge-list table.
The plaintext output is one line per edge in source order.
"""

# ruff: noqa: RUF001 — the renderer intentionally emits Unicode arrow glyphs.

from __future__ import annotations

from html import escape

from .parser import DiagramEdge, DiagramError, DiagramGraph, DiagramNode, parse_diagram

_ARROW_DOWN = "↓"
_ARROW_RIGHT = "→"
_PLAIN_CONNECTOR = "—"
_DECISION_PREFIX = "◇"

_TABLE_STYLE = (
    "border-collapse:separate;border-spacing:4px;margin:0 auto;"
    "mso-table-lspace:0;mso-table-rspace:0"
)
_BOX = (
    '<table role="presentation" style="border-collapse:collapse;margin:0 auto">'
    '<tbody><tr><td style="border:1px solid #3d3d3d;padding:6px 10px;'
    'text-align:center;background:#ffffff">{label}</td></tr></tbody></table>'
)
_NODE_CELL = '<td style="text-align:center;vertical-align:top;padding:4px">{box}</td>'
_ARROW_CELL = '<td style="text-align:center;padding:2px;color:#555555">{text}</td>'
_EDGE_LIST_CELL = "border:1px solid #dddddd;padding:4px 8px"


def render_diagram_html(source: str) -> str:
    """
    Render a Mermaid flowchart to an email-safe HTML table.

    A tree graph renders a level grid with box cells and arrow glyphs. A cycle,
    a merge or multiple roots render a deterministic edge-list table instead.
    Unparseable source (only reachable when a ``Diagram`` is built by hand)
    degrades to an escaped ``<pre>`` block instead of raising.

    Args:
        source: The ``mermaid`` fence body.

    Returns:
        The rendered HTML fragment.

    """
    try:
        graph = parse_diagram(source)
    except DiagramError:
        return f"<pre>{escape(source, quote=False)}</pre>"
    if _is_tree(graph):
        return _render_tree_html(graph)
    return _render_edge_list_html(graph)


def diagram_to_text(source: str) -> str:
    """
    Render a Mermaid flowchart to one plaintext line per edge.

    Edges keep their source order and use ``→`` for ``-->`` and ``—`` for
    ``---``, with `` (label)`` appended for a labelled edge. Nodes with no edges
    follow the edge lines in declaration order, one label per line.

    Args:
        source: The ``mermaid`` fence body.

    Returns:
        The plaintext diagram, or the trimmed source when it cannot be parsed.

    """
    try:
        graph = parse_diagram(source)
    except DiagramError:
        return source.strip()
    lines: list[str] = []
    for edge in graph.edges:
        glyph = _ARROW_RIGHT if edge.connector == "-->" else _PLAIN_CONNECTOR
        source = _label_of(graph, edge.source)
        target = _label_of(graph, edge.target)
        line = f"{source} {glyph} {target}"
        if edge.label:
            line = f"{line} ({edge.label})"
        lines.append(line)
    connected = _connected_ids(graph)
    for node in graph.nodes:
        if node.id not in connected:
            lines.append(node.label)
    return "\n".join(lines)


def _is_tree(graph: DiagramGraph) -> bool:
    """Report whether the graph is a single-rooted, acyclic tree with no merges."""
    if not graph.nodes:
        return False
    indegree = _indegree(graph)
    roots = [node for node in graph.nodes if indegree[node.id] == 0]
    if len(roots) != 1:
        return False
    if any(count > 1 for count in indegree.values()):
        return False
    seen: set[str] = set()
    stack = [roots[0].id]
    while stack:
        current = stack.pop()
        if current in seen:
            return False
        seen.add(current)
        stack.extend(edge.target for edge in graph.edges if edge.source == current)
    return len(seen) == len(graph.nodes)


def _indegree(graph: DiagramGraph) -> dict[str, int]:
    """Count incoming edges per node id."""
    indegree = {node.id: 0 for node in graph.nodes}
    for edge in graph.edges:
        indegree[edge.target] += 1
    return indegree


def _connected_ids(graph: DiagramGraph) -> set[str]:
    """Return every node id that participates in at least one edge."""
    return {edge.source for edge in graph.edges} | {edge.target for edge in graph.edges}


def _levels(
    graph: DiagramGraph,
) -> tuple[list[list[DiagramNode]], dict[int, list[DiagramEdge]]]:
    """Group tree nodes by distance from the root and bucket edges by level."""
    indegree = _indegree(graph)
    root = next(node for node in graph.nodes if indegree[node.id] == 0)
    levels: list[list[DiagramNode]] = []
    current = [root]
    seen = {root.id}
    while current:
        levels.append(current)
        following: list[DiagramNode] = []
        for node in current:
            for edge in graph.edges:
                if edge.source != node.id or edge.target in seen:
                    continue
                seen.add(edge.target)
                following.append(graph.by_id[edge.target])
        current = following
    level_of = {node.id: index for index, level in enumerate(levels) for node in level}
    edges_by_level: dict[int, list[DiagramEdge]] = {}
    for edge in graph.edges:
        edges_by_level.setdefault(level_of[edge.source], []).append(edge)
    return levels, edges_by_level


def _render_tree_html(graph: DiagramGraph) -> str:
    """Render a tree graph as a level grid in the graph's direction."""
    levels, edges_by_level = _levels(graph)
    if graph.direction == "LR":
        return _render_lr(levels, edges_by_level)
    return _render_td(levels, edges_by_level)


def _render_td(
    levels: list[list[DiagramNode]],
    edges_by_level: dict[int, list[DiagramEdge]],
) -> str:
    """Render top-to-bottom levels as table rows with ``↓`` connectors."""
    rows: list[str] = []
    for index, level in enumerate(levels):
        cells = "".join(_NODE_CELL.format(box=_box(node)) for node in level)
        rows.append(f"<tr>{cells}</tr>")
        if index + 1 < len(levels):
            arrows = "".join(
                _ARROW_CELL.format(text=_arrow_text(edge, _ARROW_DOWN))
                for edge in edges_by_level.get(index, [])
            )
            rows.append(f"<tr>{arrows}</tr>")
    return (
        f'<table role="presentation" style="{_TABLE_STYLE}"><tbody>'
        + "".join(rows)
        + "</tbody></table>"
    )


def _render_lr(
    levels: list[list[DiagramNode]],
    edges_by_level: dict[int, list[DiagramEdge]],
) -> str:
    """Render left-to-right levels as table columns with ``→`` connectors."""
    columns: list[str] = []
    for index, level in enumerate(levels):
        boxes = "".join(
            f"<tr>{_NODE_CELL.format(box=_box(node))}</tr>" for node in level
        )
        columns.append(
            '<td style="vertical-align:middle;padding:4px">'
            '<table role="presentation" style="border-collapse:collapse">'
            f"<tbody>{boxes}</tbody></table></td>"
        )
        if index + 1 < len(levels):
            arrows = "".join(
                f"<tr>{_ARROW_CELL.format(text=_arrow_text(edge, _ARROW_RIGHT))}</tr>"
                for edge in edges_by_level.get(index, [])
            )
            columns.append(
                '<td style="vertical-align:middle;padding:4px">'
                '<table role="presentation" style="border-collapse:collapse">'
                f"<tbody>{arrows}</tbody></table></td>"
            )
    return (
        f'<table role="presentation" style="{_TABLE_STYLE}"><tbody><tr>'
        + "".join(columns)
        + "</tr></tbody></table>"
    )


def _render_edge_list_html(graph: DiagramGraph) -> str:
    """Render a non-tree graph as a deterministic edge-list table."""
    rows: list[str] = []
    for edge in graph.edges:
        glyph = _ARROW_RIGHT if edge.connector == "-->" else _PLAIN_CONNECTOR
        rows.append(
            "<tr>"
            f'<td style="{_EDGE_LIST_CELL}">{_label_html(graph, edge.source)}</td>'
            f'<td style="{_EDGE_LIST_CELL};text-align:center">'
            f"{_arrow_text(edge, glyph)}</td>"
            f'<td style="{_EDGE_LIST_CELL}">{_label_html(graph, edge.target)}</td>'
            "</tr>"
        )
    connected = _connected_ids(graph)
    for node in graph.nodes:
        if node.id not in connected:
            rows.append(
                "<tr>"
                f'<td colspan="3" style="{_EDGE_LIST_CELL};text-align:center">'
                f"{escape(node.label, quote=False)}</td>"
                "</tr>"
            )
    return (
        '<table role="presentation" style="border-collapse:collapse;margin:0 auto">'
        f"<tbody>{''.join(rows)}</tbody></table>"
    )


def _box(node: DiagramNode) -> str:
    """Render one node as a bordered presentation-table box."""
    label = escape(node.label, quote=False)
    if node.decision:
        label = f"{_DECISION_PREFIX} {label}"
    return _BOX.format(label=label)


def _arrow_text(edge: DiagramEdge, glyph: str) -> str:
    """Render an arrow glyph with its optional label before it."""
    if edge.label:
        return f"{escape(edge.label, quote=False)} {glyph}"
    return glyph


def _label_html(graph: DiagramGraph, node_id: str) -> str:
    """Return the escaped visible label for a node id."""
    return escape(_label_of(graph, node_id), quote=False)


def _label_of(graph: DiagramGraph, node_id: str) -> str:
    """Return the visible label for a node id, or the id when unknown."""
    node = graph.by_id.get(node_id)
    return node.label if node is not None else node_id
