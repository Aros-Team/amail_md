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
Render parsed TeX to email-safe HTML and to readable plaintext.

The HTML output uses only ``sup``, ``sub``, ``span``, ``table``, ``tbody``,
``tr`` and ``td`` with inline styles. It never emits an image, SVG, MathML,
script, style block or external reference (ADR-017). The plaintext output uses
Unicode superscripts/subscripts where every character maps, ``a/b`` for
fractions and ``√`` for square roots.
"""

from __future__ import annotations

from html import escape

from .tex import (
    _Frac,
    _Group,
    _Literal,
    _MathError,
    _Node,
    _Sqrt,
    _Sub,
    _Sup,
    _Text,
    _TextLiteral,
    parse_tex,
)

# Superscript and subscript Unicode maps. Scripts containing any character
# outside the matching map fall back to ``^(...)`` / ``_(...)``.
_SUPERSCRIPTS: dict[str, str] = {
    "0": "⁰",
    "1": "¹",
    "2": "²",
    "3": "³",
    "4": "⁴",
    "5": "⁵",
    "6": "⁶",
    "7": "⁷",
    "8": "⁸",
    "9": "⁹",
    "+": "⁺",
    "-": "⁻",
    "=": "⁼",
    "(": "⁽",
    ")": "⁾",
    "n": "ⁿ",
    "i": "ⁱ",
}
_SUBSCRIPTS: dict[str, str] = {
    "0": "₀",
    "1": "₁",
    "2": "₂",
    "3": "₃",
    "4": "₄",
    "5": "₅",
    "6": "₆",
    "7": "₇",
    "8": "₈",
    "9": "₉",
    "+": "₊",
    "-": "₋",
    "=": "₌",
    "(": "₍",
    ")": "₎",
    "a": "ₐ",
    "e": "ₑ",
    "h": "ₕ",
    "i": "ᵢ",
    "j": "ⱼ",
    "k": "ₖ",
    "l": "ₗ",
    "m": "ₘ",
    "n": "ₙ",
    "o": "ₒ",
    "p": "ₚ",
    "r": "ᵣ",
    "s": "ₛ",
    "t": "ₜ",
    "u": "ᵤ",
    "v": "ᵥ",
    "x": "ₓ",
}

_FRACTION_TABLE_STYLE = (
    "display:inline-table;vertical-align:middle;"
    "border-collapse:collapse;margin:0 1px"
)
_FRACTION_NUMERATOR_STYLE = (
    "border-bottom:1px solid #000;text-align:center;padding:0 3px"
)
_FRACTION_DENOMINATOR_STYLE = "text-align:center;padding:0 3px"


def render_math_html(tex: str, display: bool = False) -> str:
    """
    Render TeX source to the email-safe math HTML wrapper.

    Inline math uses ``<span class="math" role="math" data-tex="...">`` and
    display math uses ``<div class="math math-display" role="math"
    data-tex="...">``. The authored TeX is preserved in ``data-tex``,
    HTML-escaped; structurally invalid TeX renders its escaped source inside
    the wrapper instead of raising.

    Args:
        tex: The TeX source without the surrounding dollar delimiters.
        display: Whether to emit the block wrapper instead of the inline one.

    Returns:
        The wrapper element with the rendered email-safe content.

    """
    try:
        nodes = parse_tex(tex)
    except _MathError:
        content = escape(tex, quote=False)
    else:
        content = _nodes_html(nodes)
    data_tex = escape(tex, quote=True)
    if display:
        return (
            '<div class="math math-display" role="math" '
            f'data-tex="{data_tex}">{content}</div>'
        )
    return '<span class="math" role="math" ' f'data-tex="{data_tex}">{content}</span>'


def math_to_text(tex: str) -> str:
    """
    Render TeX source to readable plaintext without tags or Markdown.

    Superscripts and subscripts use Unicode characters when every character has
    a mapping and ``^(...)`` / ``_(...)`` otherwise. Fractions render ``a/b``
    with parentheses around compound sides, square roots render ``√x`` or
    ``√(x+1)``, and symbols render their Unicode characters. Broken TeX
    degrades to its source.

    Args:
        tex: The TeX source without the surrounding dollar delimiters.

    Returns:
        The readable plaintext form of the expression.

    """
    try:
        nodes = parse_tex(tex)
    except _MathError:
        return tex
    return _nodes_text(nodes)


def _nodes_html(nodes: list[_Node]) -> str:
    """Render a node list to HTML."""
    return "".join(_node_html(node) for node in nodes)


def _node_html(node: _Node) -> str:
    """Render one AST node to HTML."""
    if isinstance(node, _Text | _TextLiteral | _Literal):
        return escape(node.value, quote=False)
    if isinstance(node, _Group):
        return _nodes_html(node.children)
    if isinstance(node, _Sup):
        return f"<sup>{_nodes_html(node.children)}</sup>"
    if isinstance(node, _Sub):
        return f"<sub>{_nodes_html(node.children)}</sub>"
    if isinstance(node, _Frac):
        return _fraction_html(node)
    return _sqrt_html(node)


def _fraction_html(node: _Frac) -> str:
    """Render a fraction as a nested presentation table."""
    numerator = _nodes_html(node.numerator)
    denominator = _nodes_html(node.denominator)
    return (
        f'<table role="presentation" style="{_FRACTION_TABLE_STYLE}">'
        "<tbody>"
        f'<tr><td style="{_FRACTION_NUMERATOR_STYLE}">{numerator}</td></tr>'
        f'<tr><td style="{_FRACTION_DENOMINATOR_STYLE}">{denominator}</td></tr>'
        "</tbody></table>"
    )


def _sqrt_html(node: _Sqrt) -> str:
    """Render a square root as ``√`` plus an overline span."""
    content = _nodes_html(node.radicand)
    return f'√<span style="text-decoration:overline">{content}</span>'


def _nodes_text(nodes: list[_Node]) -> str:
    """Render a node list to plaintext."""
    return "".join(_node_text(node) for node in nodes)


def _node_text(node: _Node) -> str:
    """Render one AST node to plaintext."""
    if isinstance(node, _Text | _TextLiteral | _Literal):
        return node.value
    if isinstance(node, _Group):
        return _nodes_text(node.children)
    if isinstance(node, _Sup):
        return _script_text(node.children, _SUPERSCRIPTS, "^")
    if isinstance(node, _Sub):
        return _script_text(node.children, _SUBSCRIPTS, "_")
    if isinstance(node, _Frac):
        numerator = _fraction_side(_nodes_text(node.numerator))
        denominator = _fraction_side(_nodes_text(node.denominator))
        return f"{numerator}/{denominator}"
    return _sqrt_text(node)


def _script_text(
    children: list[_Node],
    mapping: dict[str, str],
    marker: str,
) -> str:
    """Render a script with Unicode characters or the ``marker(...)`` form."""
    script = _nodes_text(children).strip()
    if all(char in mapping for char in script):
        return "".join(mapping[char] for char in script)
    return f"{marker}({script})"


def _fraction_side(value: str) -> str:
    """Wrap a compound fraction side in parentheses."""
    stripped = value.strip()
    if len(stripped) > 1:
        return f"({stripped})"
    return stripped


def _sqrt_text(node: _Sqrt) -> str:
    """Render a square root, parenthesizing compound radicands."""
    radicand = _nodes_text(node.radicand).strip()
    if len(radicand) > 1:
        return f"√({radicand})"
    return f"√{radicand}"
