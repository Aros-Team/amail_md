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
Parser for the supported Mermaid flowchart subset (ADR-017).

The grammar is deliberately small: one ``flowchart TD``/``flowchart LR`` header,
process nodes ``ID[Label]``, decision nodes ``ID{Label}``, bare ids, arrow edges
``A --> B``, plain connectors ``A --- B`` and pipe-delimited edge labels
``A -->|Yes| B``. A line may chain edges (``A --> B --> C``). Anything outside
this grammar raises :class:`DiagramError`, which the segmenter turns into a
plain code fallback.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_HEADER = re.compile(r"flowchart\s+(TD|LR)", re.IGNORECASE)
_NODE = re.compile(
    r"(?P<id>[A-Za-z][A-Za-z0-9_]*)(?:\[(?P<square>[^\]]*)\]|\{(?P<curly>[^}]*)\})?"
)
_CONNECTOR = re.compile(r"(?P<conn>-->|---)(?:\|(?P<label>[^|]*)\|)?")
_QUOTED = ('"', "'")


class DiagramError(ValueError):
    """Signal Mermaid source outside the supported subset."""


@dataclass(slots=True)
class DiagramNode:
    """
    One node of a parsed flowchart.

    Attributes:
        id: The Mermaid identifier used by edges; never rendered visibly.
        label: The visible label, either authored or the id for a bare id.
        decision: Whether the node was declared with ``{...}`` (a decision).
        declared: Whether the label was authored, not inferred from the id.

    """

    id: str
    label: str
    decision: bool
    declared: bool


@dataclass(slots=True)
class DiagramEdge:
    """
    One edge between two nodes.

    Attributes:
        source: Source node id.
        target: Target node id.
        connector: ``-->`` for an arrow or ``---`` for a plain connector.
        label: The pipe-delimited label, without the pipes, or ``None``.

    """

    source: str
    target: str
    connector: str
    label: str | None


@dataclass(slots=True)
class DiagramGraph:
    """
    A parsed flowchart ready for rendering.

    Attributes:
        direction: ``TD`` (top-to-bottom) or ``LR`` (left-to-right).
        nodes: Nodes in first-reference order.
        edges: Edges in source order.
        by_id: Lookup of node id to node, for label resolution.

    """

    direction: str
    nodes: list[DiagramNode] = field(default_factory=list)
    edges: list[DiagramEdge] = field(default_factory=list)
    by_id: dict[str, DiagramNode] = field(default_factory=dict)


def parse_diagram(source: str) -> DiagramGraph:
    """
    Parse a supported Mermaid flowchart.

    Args:
        source: The ``mermaid`` fence body, with or without a trailing newline.

    Returns:
        The parsed graph with direction, nodes and edges.

    Raises:
        DiagramError: When the header is missing/unsupported or any statement
            leaves the supported grammar.

    """
    lines = [line.strip() for line in source.splitlines()]
    meaningful = [line for line in lines if line]
    if not meaningful:
        raise DiagramError("empty diagram")

    header = _HEADER.fullmatch(meaningful[0])
    if header is None:
        raise DiagramError("unsupported header")
    graph = DiagramGraph(direction=header.group(1).upper())
    for line in meaningful[1:]:
        _parse_statement(line, graph)
    return graph


def _parse_statement(line: str, graph: DiagramGraph) -> None:
    """Parse one node declaration or chain of edges into ``graph``."""
    position = 0
    source_ref, position = _match_node(line, position)
    _reference(graph, source_ref)
    while position < len(line):
        position = _skip_spaces(line, position)
        if position >= len(line):
            return
        connector = _CONNECTOR.match(line, position)
        if connector is None:
            raise DiagramError(f"unsupported syntax: {line[position:]!r}")
        position = connector.end()
        label = _edge_label(connector.group("label"))
        position = _skip_spaces(line, position)
        target_ref, position = _match_node(line, position)
        _reference(graph, target_ref)
        graph.edges.append(
            DiagramEdge(
                source=source_ref[0],
                target=target_ref[0],
                connector=connector.group("conn"),
                label=label,
            )
        )
        source_ref = target_ref


def _match_node(line: str, position: int) -> tuple[tuple[str, str | None, bool], int]:
    """Match a node reference at ``position`` and return it with the new cursor."""
    match = _NODE.match(line, position)
    if match is None:
        raise DiagramError(f"expected a node at {line[position:]!r}")
    node_id = match.group("id")
    square = match.group("square")
    curly = match.group("curly")
    if square is not None:
        label = _node_label(square)
        return (node_id, label, False), match.end()
    if curly is not None:
        label = _node_label(curly)
        return (node_id, label, True), match.end()
    return (node_id, None, False), match.end()


def _node_label(raw: str) -> str:
    """Validate and return an authored node label."""
    label = raw.strip()
    if not label:
        raise DiagramError("empty node label")
    if len(label) >= 2 and label[0] == label[-1] and label[0] in _QUOTED:
        raise DiagramError("quoted node labels are not supported")
    return label


def _edge_label(raw: str | None) -> str | None:
    """Validate and return an authored edge label, or ``None``."""
    if raw is None:
        return None
    label = raw.strip()
    if not label:
        raise DiagramError("empty edge label")
    return label


def _skip_spaces(line: str, position: int) -> int:
    """Advance past spaces and tabs between two tokens."""
    while position < len(line) and line[position].isspace():
        position += 1
    return position


def _reference(graph: DiagramGraph, ref: tuple[str, str | None, bool]) -> None:
    """Register a node reference, resolving bare ids and conflicting labels."""
    node_id, label, decision = ref
    existing = graph.by_id.get(node_id)
    if existing is None:
        node = DiagramNode(
            id=node_id,
            label=label if label is not None else node_id,
            decision=decision,
            declared=label is not None,
        )
        graph.by_id[node_id] = node
        graph.nodes.append(node)
        return
    if label is None:
        return
    if existing.declared:
        if existing.label != label or existing.decision != decision:
            raise DiagramError(f"conflicting declaration for node {node_id}")
        return
    existing.label = label
    existing.decision = decision
    existing.declared = True
