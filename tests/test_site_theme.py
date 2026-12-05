"""Tests for the Zensical documentation theme configuration."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path
from typing import cast

REPO_ROOT = Path(__file__).resolve().parent.parent
ZENSICAL_TOML = REPO_ROOT / "zensical.toml"
EXTRA_CSS = REPO_ROOT / "docs" / "stylesheets" / "extra.css"
PLAYGROUND_ACCENT = "#0f766e"
TEAL_FAMILY = {"#0f766e", "#2dd4bf"}


def _load_config() -> dict[str, object]:
    """Load the Zensical configuration from the repository root."""
    with ZENSICAL_TOML.open("rb") as handle:
        return tomllib.load(handle)


def _palettes(config: dict[str, object]) -> list[dict[str, object]]:
    """Return the configured theme palettes as plain mappings."""
    project = cast(dict[str, object], config["project"])
    theme = cast(dict[str, object], project["theme"])
    return cast(list[dict[str, object]], theme["palette"])


def _css_values(css: str, variable: str) -> list[str]:
    """Return every declared value of a CSS custom property."""
    matches = re.findall(rf"{re.escape(variable)}\s*:\s*([^;]+);", css, re.IGNORECASE)
    assert matches, f"{variable} is not declared in extra.css"
    return [match.strip().lower() for match in matches]


def test_site_theme_palettes_use_playground_teal() -> None:
    """Both light and dark palettes resolve to the playground teal accent."""
    palettes = _palettes(_load_config())

    assert [palette["scheme"] for palette in palettes] == ["default", "slate"]
    for palette in palettes:
        assert palette["primary"] == "custom"
        assert palette["accent"] == "custom"

    css = EXTRA_CSS.read_text(encoding="utf-8")
    for variable in ("--md-primary-fg-color", "--md-accent-fg-color"):
        values = _css_values(css, variable)
        assert values[0] == PLAYGROUND_ACCENT
        assert set(values) <= TEAL_FAMILY


def test_site_theme_config_excludes_blue_violet_literals() -> None:
    """The theme configuration never ships the rejected blue-violet palette."""
    config = ZENSICAL_TOML.read_text(encoding="utf-8").lower()

    assert "indigo" not in config
    assert "purple" not in config
