"""Tests for the comrak comrak adapter and the parser factory."""

from __future__ import annotations

import sys
from types import ModuleType

import pytest

import amail_md
import amail_md.core.orchestrator as orchestrator
from amail_md import verify_markdown
from amail_md.core.models.email_structure.button import Button
from amail_md.core.orchestrator import markdown_to_email_parts
from amail_md.core.ports.generic_token import GenericToken
from amail_md.core.services.segmenter.engine import segment
from amail_md.infrastructure.adapters import comrak_parser
from amail_md.infrastructure.adapters.comrak_parser import ComrakParser
from amail_md.infrastructure.adapters.markdown_parser import MarkdownItParser
from amail_md.infrastructure.adapters.parser import (
    ParserUnavailableError,
    get_parser,
)

COMRAK_MODULE = "amail_md_comrak"


def _token(
    token_type: str,
    *,
    tag: str = "",
    nesting: int = 0,
    content: str = "",
    attrs: dict[str, str] | None = None,
    info: str = "",
    line: int = 1,
    column: int = 1,
    children: list[dict] | None = None,
) -> dict:
    """Build one comrak token dict with the documented keys."""
    return {
        "type": token_type,
        "tag": tag,
        "nesting": nesting,
        "content": content,
        "attrs": attrs or {},
        "info": info,
        "line": line,
        "column": column,
        "children": children or [],
    }


def _install_fake_comrak(
    monkeypatch: pytest.MonkeyPatch,
    tokens: list[dict] | None = None,
) -> dict[str, list[str]]:
    """Install a fake ``amail_md_comrak`` module and record parsed sources."""
    calls: dict[str, list[str]] = {"sources": []}
    module = ModuleType(COMRAK_MODULE)

    def parse_tokens(text: str) -> list[dict]:
        calls["sources"].append(text)
        return list(tokens or [])

    module.parse_tokens = parse_tokens  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, COMRAK_MODULE, module)
    return calls


def _drop_comrak(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make importing ``amail_md_comrak`` fail deterministically."""
    monkeypatch.setitem(sys.modules, COMRAK_MODULE, None)


def test_comrak_parser_parse_converts_nested_tokens_exactly(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Nested children, attrs, tag, nesting, info and positions convert 1:1."""
    tokens = [
        _token("heading_open", tag="h1", nesting=1, line=3, column=1),
        _token(
            "inline",
            content="Hello [x](https://example.com)",
            line=3,
            column=3,
            children=[
                _token("text", content="Hello ", line=3, column=3),
                _token(
                    "link_open",
                    tag="a",
                    nesting=1,
                    attrs={"href": "https://example.com", "class": "button"},
                    line=3,
                    column=9,
                ),
                _token("link_close", tag="a", nesting=-1, line=3, column=28),
            ],
        ),
        _token("heading_close", tag="h1", nesting=-1, line=3, column=31),
    ]
    _install_fake_comrak(monkeypatch, tokens)

    parsed = ComrakParser().parse("# ignored by the fake comrak module\n")

    assert parsed == [
        GenericToken(type="heading_open", tag="h1", nesting=1, line=3, column=1),
        GenericToken(
            type="inline",
            content="Hello [x](https://example.com)",
            line=3,
            column=3,
            children=[
                GenericToken(type="text", content="Hello ", line=3, column=3),
                GenericToken(
                    type="link_open",
                    tag="a",
                    nesting=1,
                    attrs={"href": "https://example.com", "class": "button"},
                    line=3,
                    column=9,
                ),
                GenericToken(type="link_close", tag="a", nesting=-1, line=3, column=28),
            ],
        ),
        GenericToken(type="heading_close", tag="h1", nesting=-1, line=3, column=31),
    ]


def test_comrak_parser_parse_passes_exact_source_to_comrak(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The adapter must forward the source unchanged to parse_tokens."""
    calls = _install_fake_comrak(monkeypatch)
    source = "# Topic\n\nBody with `code`\n"

    ComrakParser().parse(source)

    assert calls["sources"] == [source]


def test_comrak_parser_parse_preserves_button_color_attrs(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A comrak link_open with button attrs keeps class and color."""
    tokens = [
        _token(
            "paragraph_open",
            tag="p",
            nesting=1,
        ),
        _token(
            "inline",
            content='[Shop](https://example.com){.button color="#dc2626"}',
            children=[
                _token(
                    "link_open",
                    tag="a",
                    nesting=1,
                    attrs={
                        "href": "https://example.com",
                        "color": "#dc2626",
                        "class": "button",
                    },
                ),
                _token("text", content="Shop"),
                _token("link_close", tag="a", nesting=-1),
            ],
        ),
        _token("paragraph_close", tag="p", nesting=-1),
    ]
    _install_fake_comrak(monkeypatch, tokens)

    parsed = ComrakParser().parse("ignored\n")
    link = parsed[1].children[0]

    assert link.attrs == {
        "href": "https://example.com",
        "color": "#dc2626",
        "class": "button",
    }


def test_get_parser_auto_selects_comrak_when_available(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``auto`` must pick the comrak adapter when the extension imports."""
    _install_fake_comrak(monkeypatch)
    monkeypatch.setenv("AMAIL_PARSER", "auto")

    assert isinstance(get_parser(), ComrakParser)


def test_get_parser_auto_falls_back_when_comrak_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``auto`` must fall back to markdown-it when the extension is missing."""
    _drop_comrak(monkeypatch)
    monkeypatch.setenv("AMAIL_PARSER", "auto")

    assert isinstance(get_parser(), MarkdownItParser)


def test_get_parser_defaults_to_auto_when_env_is_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An unset ``AMAIL_PARSER`` behaves as ``auto`` and can fall back."""
    _drop_comrak(monkeypatch)
    monkeypatch.delenv("AMAIL_PARSER", raising=False)

    assert isinstance(get_parser(), MarkdownItParser)


def test_get_parser_markdown_it_selection_ignores_comrak(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``markdown-it`` must win even when the comrak extension is importable."""
    _install_fake_comrak(monkeypatch)
    monkeypatch.setenv("AMAIL_PARSER", "markdown-it")

    assert isinstance(get_parser(), MarkdownItParser)


def test_get_parser_comrak_selection_raises_when_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An explicit ``comrak`` request must not silently fall back."""
    _drop_comrak(monkeypatch)
    monkeypatch.setenv("AMAIL_PARSER", "comrak")

    with pytest.raises(ParserUnavailableError, match=COMRAK_MODULE):
        get_parser()


def test_get_parser_rejects_unknown_selection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An unknown ``AMAIL_PARSER`` value must be reported, not guessed."""
    monkeypatch.setenv("AMAIL_PARSER", "rust")

    with pytest.raises(ValueError, match="AMAIL_PARSER"):
        get_parser()


def test_get_parser_explicit_selection_overrides_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An explicit selection argument takes precedence over the environment."""
    _install_fake_comrak(monkeypatch)
    monkeypatch.setenv("AMAIL_PARSER", "comrak")

    assert isinstance(get_parser("markdown-it"), MarkdownItParser)


def test_verify_markdown_uses_parser_factory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``verify_markdown`` must obtain its parser from the factory."""
    calls: list[str] = []

    class RecordingParser:
        def parse(self, source: str) -> list[GenericToken]:
            calls.append(source)
            return MarkdownItParser().parse(source)

    monkeypatch.setattr(amail_md, "get_parser", lambda: RecordingParser())
    source = "# Title\n\nBody\n"

    assert verify_markdown(source) == []
    assert calls == [source]


def test_markdown_to_email_parts_uses_parser_factory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``markdown_to_email_parts`` must obtain its parser from the factory."""
    calls: list[str] = []

    class RecordingParser:
        def parse(self, source: str) -> list[GenericToken]:
            calls.append(source)
            return MarkdownItParser().parse(source)

    monkeypatch.setattr(orchestrator, "get_parser", lambda: RecordingParser())

    result = markdown_to_email_parts("# Title\n")

    assert calls == ["# Title\n"]
    assert [type(element).__name__ for element in result["elements"]] == ["Heading"]


def test_verify_markdown_works_with_fallback_parser(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The public verifier must run through the selected markdown-it fallback."""
    _drop_comrak(monkeypatch)
    monkeypatch.setenv("AMAIL_PARSER", "markdown-it")
    captured: dict[str, object] = {}
    real_get_parser = amail_md.get_parser

    def recording_get_parser() -> object:
        parser = real_get_parser()
        captured["parser"] = parser
        return parser

    monkeypatch.setattr(amail_md, "get_parser", recording_get_parser)

    assert verify_markdown("# Title\n\nBody\n") == []
    assert isinstance(captured["parser"], MarkdownItParser)


def test_comrak_parser_real_comrak_converts_tokens() -> None:
    """Real extension: heading tokens convert into GenericToken objects."""
    pytest.importorskip(COMRAK_MODULE)

    parsed = ComrakParser().parse("# Hello\n")

    assert [token.type for token in parsed] == [
        "heading_open",
        "inline",
        "heading_close",
    ]
    assert parsed[1].children[0].content == "Hello"
    assert (parsed[0].line, parsed[0].column) == (1, 1)


def test_comrak_parser_real_comrak_preserves_button_attrs() -> None:
    """Real extension: ``{.button color=...}`` survives into the Button model."""
    pytest.importorskip(COMRAK_MODULE)

    parsed = ComrakParser().parse(
        '[Shop](https://example.com){.button color="#dc2626"}\n'
    )
    links = [
        child
        for token in parsed
        for child in token.children
        if child.type == "link_open"
    ]

    assert links[0].attrs == {
        "href": "https://example.com",
        "class": "button",
        "color": "#dc2626",
    }
    elements = segment(parsed)
    assert isinstance(elements[0], Button)
    assert elements[0].color == "#dc2626"
    assert elements[0].text == "Shop"


def test_project_venv_auto_selects_real_comrak(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The default dependency must make ``auto`` resolve to the real comrak parser."""
    monkeypatch.delenv("AMAIL_PARSER", raising=False)

    assert comrak_parser.comrak_available()
    assert isinstance(get_parser(), ComrakParser)


def test_project_venv_markdown_it_remains_explicit_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Explicit ``markdown-it`` must win even with the real comrak wheel installed."""
    assert comrak_parser.comrak_available()
    monkeypatch.setenv("AMAIL_PARSER", "markdown-it")

    assert isinstance(get_parser(), MarkdownItParser)
