"""
Drift guard for the documented syntax-highlighting languages.

The contract in ``docs/planning/contracts.md`` lists the languages accepted by
``highlight()`` inside a machine-readable marker block. These tests fail when
the documentation and ``SUPPORTED_LANGUAGES`` stop agreeing, or when
``text``/``plaintext`` creep back in as supported languages.
"""

from __future__ import annotations

from pathlib import Path

from amail_md.infrastructure.adapters.highlight import SUPPORTED_LANGUAGES

_CONTRACT = Path(__file__).resolve().parents[1] / "docs" / "planning" / "contracts.md"
_BEGIN = "<!-- BEGIN HIGHLIGHT_LANGUAGES -->"
_END = "<!-- END HIGHLIGHT_LANGUAGES -->"


def _documented_languages() -> list[str]:
    """
    Return the highlight languages listed in the contract marker block.

    Returns:
        One entry per non-empty, non-fence line between the markers, in
        document order.

    """
    text = _CONTRACT.read_text(encoding="utf-8")
    assert text.count(_BEGIN) == 1, "contract must have exactly one start marker"
    assert text.count(_END) == 1, "contract must have exactly one end marker"
    block = text.split(_BEGIN, 1)[1].split(_END, 1)[0]

    languages: list[str] = []
    for line in block.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("```"):
            continue
        languages.append(stripped)
    return languages


def test_contract_documented_languages_match_allowlist() -> None:
    """The documented languages are exactly ``SUPPORTED_LANGUAGES``."""
    documented = _documented_languages()

    assert documented, "the contract must document at least one language"
    assert len(documented) == len(set(documented)), "duplicate documented language"
    assert set(documented) == set(SUPPORTED_LANGUAGES), (
        "documented languages and SUPPORTED_LANGUAGES must match; "
        f"documented-only={sorted(set(documented) - SUPPORTED_LANGUAGES)} "
        f"allowlist-only={sorted(SUPPORTED_LANGUAGES - set(documented))}"
    )


def test_text_and_plaintext_are_neither_documented_nor_supported() -> None:
    """``text`` and ``plaintext`` are plain code, not highlight languages."""
    documented = _documented_languages()

    assert "text" not in documented
    assert "plaintext" not in documented
    assert "text" not in SUPPORTED_LANGUAGES
    assert "plaintext" not in SUPPORTED_LANGUAGES
