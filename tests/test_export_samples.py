"""Tests for the playground sample exporter and its committed fixture."""

from __future__ import annotations

import json
import sys
from pathlib import Path

# scripts/ is not a package; add it so we can import the exporter module.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import export_playground_samples as exporter

from amail_md.core.services.configurer.engine import parse_frontmatter

EXPECTED_IDS = [
    "newsletter",
    "welcome",
    "product-launch",
    "gfm-showcase",
    "transactional",
    "blank",
]

THEME_KEYS = {
    "font_family",
    "h1_font_family",
    "h2_font_family",
    "h3_font_family",
    "h4_font_family",
    "h5_font_family",
    "h6_font_family",
    "background_color",
    "text_color",
    "accent_color",
    "border_radius",
    "content_width",
    "resources-origin",
}


def test_exporter_exposes_the_documented_functions() -> None:
    """The exporter module must expose build, render, write and main."""
    for name in ("build_payload", "render_sample", "write_payload", "main"):
        assert callable(getattr(exporter, name)), name


def test_build_payload_is_deterministic() -> None:
    """Two builds from the same sources must be equal."""
    assert exporter.build_payload() == exporter.build_payload()


def test_build_payload_lists_the_six_samples_in_fixed_order() -> None:
    """The payload has schema version 1 and the fixed curated order."""
    payload = exporter.build_payload()
    assert payload["schemaVersion"] == 1
    assert [sample["id"] for sample in payload["samples"]] == EXPECTED_IDS


def test_every_sample_renders_non_empty_html_and_text() -> None:
    """Each sample renders an email document plus non-empty text."""
    for sample in exporter.build_payload()["samples"]:
        assert sample["html"].startswith("<!doctype html>"), sample["id"]
        assert sample["text"].strip(), sample["id"]
        assert sample["html"] != sample["markdown"], sample["id"]


def test_every_sample_has_no_lint_warnings() -> None:
    """Curated samples must render without any lint or highlight warnings."""
    for sample in exporter.build_payload()["samples"]:
        assert sample["warnings"] == [], sample["id"]


def test_no_sample_renders_a_literal_container_block() -> None:
    """Unsupported container markers must not leak into rendered paragraphs."""
    for sample in exporter.build_payload()["samples"]:
        html = sample["html"]
        assert "<p>::: spacer" not in html, sample["id"]
        assert "<p>::: columns" not in html, sample["id"]
        assert "<p>::: column" not in html, sample["id"]


def test_every_sample_markdown_has_theme_only_frontmatter() -> None:
    """Each sample opens with valid frontmatter limited to theme keys."""
    for sample in exporter.build_payload()["samples"]:
        frontmatter = parse_frontmatter(sample["markdown"])
        assert frontmatter.line_offset > 0, sample["id"]
        assert frontmatter.config is not None, sample["id"]
        assert set(frontmatter.config) <= THEME_KEYS, sample["id"]
        assert str(frontmatter.config["accent_color"]).lower() == "#0f766e"


def test_generated_file_matches_a_fresh_payload(tmp_path: Path) -> None:
    """The committed fixture must equal a freshly exported payload."""
    fresh = tmp_path / "fresh.json"
    exporter.write_payload(exporter.build_payload(), fresh)
    assert fresh.read_bytes() == exporter.DEFAULT_OUT.read_bytes()


def test_check_mode_returns_zero_for_the_committed_fixture() -> None:
    """`--check` succeeds when the committed fixture is current."""
    assert exporter.main(["--check"]) == 0


def test_check_mode_returns_one_for_a_stale_fixture(tmp_path: Path) -> None:
    """`--check` fails without rewriting when the target is stale."""
    stale = tmp_path / "stale.json"
    stale.write_text("{}\n", encoding="utf-8")
    assert exporter.main(["--check", "--out", str(stale)]) == 1
    assert stale.read_text(encoding="utf-8") == "{}\n"


def test_out_writes_the_requested_path(tmp_path: Path) -> None:
    """`--out` writes the freshly built payload to the given path."""
    out = tmp_path / "samples.json"
    assert exporter.main(["--out", str(out)]) == 0
    assert json.loads(out.read_text(encoding="utf-8")) == exporter.build_payload()
