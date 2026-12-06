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
Tokenizer and parser for the supported TeX subset.

The grammar is deliberately small (ADR-017): scripts, fractions, square roots,
literal text and a fixed table of Greek letters, operators and arrows. Unknown
commands become literal nodes so parsing can continue, and structural errors
(unbalanced braces, a command missing its argument group) raise
:class:`_MathError`, which callers turn into a whole-expression literal
fallback.
"""

# ruff: noqa: RUF001 — the symbol table intentionally contains Greek glyphs.

from __future__ import annotations

from dataclasses import dataclass

# Commands that map directly to a single Unicode character in both HTML and
# plaintext output.
_SYMBOLS: dict[str, str] = {
    # Greek, lowercase.
    "alpha": "α",
    "beta": "β",
    "gamma": "γ",
    "delta": "δ",
    "epsilon": "ε",
    "varepsilon": "ε",
    "zeta": "ζ",
    "eta": "η",
    "theta": "θ",
    "vartheta": "ϑ",
    "iota": "ι",
    "kappa": "κ",
    "lambda": "λ",
    "mu": "μ",
    "nu": "ν",
    "xi": "ξ",
    "pi": "π",
    "varpi": "ϖ",
    "rho": "ρ",
    "varrho": "ϱ",
    "sigma": "σ",
    "varsigma": "ς",
    "tau": "τ",
    "upsilon": "υ",
    "phi": "φ",
    "varphi": "φ",
    "chi": "χ",
    "psi": "ψ",
    "omega": "ω",
    # Greek, uppercase.
    "Gamma": "Γ",
    "Delta": "Δ",
    "Theta": "Θ",
    "Lambda": "Λ",
    "Xi": "Ξ",
    "Pi": "Π",
    "Sigma": "Σ",
    "Upsilon": "Υ",
    "Phi": "Φ",
    "Psi": "Ψ",
    "Omega": "Ω",
    # Operators and their aliases.
    "times": "×",
    "pm": "±",
    "le": "≤",
    "leq": "≤",
    "ge": "≥",
    "geq": "≥",
    "ne": "≠",
    "neq": "≠",
    "infty": "∞",
    # Arrows.
    "to": "→",
    "rightarrow": "→",
    "leftarrow": "←",
    "leftrightarrow": "↔",
    "Rightarrow": "⇒",
    "Leftarrow": "⇐",
    "uparrow": "↑",
    "downarrow": "↓",
}

# Characters that end a plain text run and start a new node.
_SPECIAL = "\\^_{}"


class _MathError(ValueError):
    """Signal structurally invalid TeX that must fall back to its source."""


@dataclass(slots=True)
class _Text:
    """Represent a run of literal expression text."""

    value: str


@dataclass(slots=True)
class _Group:
    """Represent a braced group whose content renders transparently."""

    children: list[_Node]


@dataclass(slots=True)
class _Sup:
    """Represent a superscript script."""

    children: list[_Node]


@dataclass(slots=True)
class _Sub:
    """Represent a subscript script."""

    children: list[_Node]


@dataclass(slots=True)
class _Frac:
    """Represent a fraction with a numerator and a denominator."""

    numerator: list[_Node]
    denominator: list[_Node]


@dataclass(slots=True)
class _Sqrt:
    """Represent a square root with its radicand."""

    radicand: list[_Node]


@dataclass(slots=True)
class _TextLiteral:
    r"""Represent ``\text{...}`` content, which renders verbatim."""

    value: str


@dataclass(slots=True)
class _Literal:
    """Represent the authored source of an unknown command."""

    value: str


_Node = _Text | _Group | _Sup | _Sub | _Frac | _Sqrt | _TextLiteral | _Literal


def parse_tex(source: str) -> list[_Node]:
    """
    Parse the supported TeX subset into an abstract syntax tree.

    Args:
        source: The TeX source without the surrounding dollar delimiters.

    Returns:
        The top-level AST nodes.

    Raises:
        _MathError: When the source has unbalanced braces or a command is
            missing its required argument group.

    """
    return _Parser(source).parse()


class _Parser:
    """Recursive-descent parser for the supported TeX subset."""

    def __init__(self, source: str) -> None:
        """Store the source and start the cursor at its first character."""
        self._source = source
        self._index = 0

    def parse(self) -> list[_Node]:
        """Return the top-level nodes of the source."""
        return self._parse_sequence(stop=None)

    def _parse_sequence(self, stop: str | None) -> list[_Node]:
        """Parse nodes until ``stop`` or the end of the source."""
        nodes: list[_Node] = []
        while self._index < len(self._source):
            char = self._source[self._index]
            if stop is not None and char == stop:
                return nodes
            if char == "}":
                raise _MathError("unexpected closing brace")
            if char == "{":
                self._index += 1
                group = self._parse_sequence(stop="}")
                self._expect_close()
                nodes.append(_Group(group))
            elif char in "^_":
                self._index += 1
                script = self._parse_script()
                nodes.append(_Sup(script) if char == "^" else _Sub(script))
            elif char == "\\":
                nodes.append(self._parse_command())
            else:
                nodes.append(self._parse_text())
        if stop is not None:
            raise _MathError("unclosed brace")
        return nodes

    def _parse_text(self) -> _Text:
        """Consume a run of non-special characters."""
        start = self._index
        while self._index < len(self._source):
            if self._source[self._index] in _SPECIAL:
                break
            self._index += 1
        return _Text(self._source[start : self._index])

    def _parse_script(self) -> list[_Node]:
        """Parse the argument of ``^`` or ``_``: one token or one group."""
        self._skip_whitespace()
        if self._index >= len(self._source):
            return []
        char = self._source[self._index]
        if char == "{":
            self._index += 1
            group = self._parse_sequence(stop="}")
            self._expect_close()
            return group
        if char == "\\":
            return [self._parse_command()]
        self._index += 1
        return [_Text(char)]

    def _parse_command(self) -> _Node:
        """Parse a backslash command, including its argument groups."""
        self._index += 1
        start = self._index
        while self._index < len(self._source) and self._source[self._index].isalpha():
            self._index += 1
        name = self._source[start : self._index]
        if not name:
            if self._index < len(self._source):
                char = self._source[self._index]
                self._index += 1
                return _Text("\\" + char)
            return _Text("\\")
        if name == "frac":
            numerator = self._parse_required_group()
            denominator = self._parse_required_group()
            return _Frac(numerator, denominator)
        if name == "sqrt":
            return _Sqrt(self._parse_required_group())
        if name == "text":
            return _TextLiteral(self._parse_raw_group())
        symbol = _SYMBOLS.get(name)
        if symbol is not None:
            return _Text(symbol)
        return _Literal("\\" + name)

    def _parse_required_group(self) -> list[_Node]:
        """Parse a required braced argument after optional whitespace."""
        self._skip_whitespace()
        if self._index >= len(self._source) or self._source[self._index] != "{":
            raise _MathError("expected an argument group")
        self._index += 1
        group = self._parse_sequence(stop="}")
        self._expect_close()
        return group

    def _parse_raw_group(self) -> str:
        """Parse a braced argument preserving its content verbatim."""
        self._skip_whitespace()
        if self._index >= len(self._source) or self._source[self._index] != "{":
            raise _MathError("expected a text argument")
        depth = 0
        start = self._index
        while self._index < len(self._source):
            char = self._source[self._index]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    content = self._source[start + 1 : self._index]
                    self._index += 1
                    return content
            self._index += 1
        raise _MathError("unclosed text argument")

    def _expect_close(self) -> None:
        """Consume the closing brace of the current group."""
        if self._index >= len(self._source) or self._source[self._index] != "}":
            raise _MathError("unclosed brace")
        self._index += 1

    def _skip_whitespace(self) -> None:
        """Advance past insignificant whitespace between tokens."""
        while self._index < len(self._source) and self._source[self._index].isspace():
            self._index += 1
