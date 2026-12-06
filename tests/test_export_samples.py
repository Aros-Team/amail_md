"""Tests for the playground sample exporter and its committed fixture."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

# scripts/ is not a package; add it so we can import the exporter module.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import export_playground_samples as exporter

from amail_md.core.services.configurer.engine import parse_frontmatter

EXPECTED_IDS = [
    "newsletter",
    "welcome",
    "product-launch",
    "gfm-showcase",
    "math-diagrams",
    "transactional",
    "blank",
]

DIRECTIVE_SAMPLE_IDS = ("gfm-showcase", "product-launch")

MATH_DIAGRAM_SAMPLE_ID = "math-diagrams"

COLUMN_CELL_HTML = {
    "gfm-showcase": (
        "<p><strong>Author once.</strong> Keep a single Markdown source for "
        "every message.</p>",
        "<p><strong>Send anywhere.</strong> Table-based HTML survives the "
        "pickiest email client.</p>",
    ),
    "product-launch": (
        "<p><strong>Built for teams.</strong> Share a starting point and keep "
        "every message on brand.</p>",
        "<p><strong>Ready in minutes.</strong> Preview real renders before you "
        "send anything.</p>",
    ),
}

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


def _sample_by_id(sample_id: str) -> dict[str, Any]:
    """Return the freshly rendered sample entry for ``sample_id``."""
    for sample in exporter.build_payload()["samples"]:
        if sample["id"] == sample_id:
            return sample
    raise AssertionError(f"missing sample {sample_id}")


def test_exporter_exposes_the_documented_functions() -> None:
    """The exporter module must expose build, render, write and main."""
    for name in ("build_payload", "render_sample", "write_payload", "main"):
        assert callable(getattr(exporter, name)), name


def test_build_payload_is_deterministic() -> None:
    """Two builds from the same sources must be equal."""
    assert exporter.build_payload() == exporter.build_payload()


def test_build_payload_lists_the_seven_samples_in_fixed_order() -> None:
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


def test_directive_samples_author_real_columns_and_spacer() -> None:
    """Both demo samples contain real column cells and a 24px spacer."""
    for sample_id in DIRECTIVE_SAMPLE_IDS:
        markdown = _sample_by_id(sample_id)["markdown"]
        lines = [line.strip() for line in markdown.splitlines()]
        assert '::: columns gap="24px"' in lines, sample_id
        assert lines.count('::: column width="50%"') == 2, sample_id
        assert '::: spacer height="24px"' in lines, sample_id


def test_directive_samples_render_two_real_columns_with_cell_text() -> None:
    """Each demo sample renders two 50% columns with its authored cell text."""
    for sample_id, cell_html in COLUMN_CELL_HTML.items():
        html = _sample_by_id(sample_id)["html"]
        assert (
            html.count('class="mj-outlook-group-fix mj-column-per-50"') == 2
        ), sample_id
        for snippet in cell_html:
            assert snippet in html, (sample_id, snippet)


def test_directive_samples_render_a_24px_spacer() -> None:
    """Each demo sample renders the authored spacer as an email-safe gap."""
    spacer_html = '<div style="height:24px;line-height:24px;">&#8202;</div>'
    for sample_id in DIRECTIVE_SAMPLE_IDS:
        assert spacer_html in _sample_by_id(sample_id)["html"], sample_id


def test_directive_samples_render_no_literal_container_markers() -> None:
    """Rendered HTML must never keep an authored ``:::`` marker."""
    for sample_id in DIRECTIVE_SAMPLE_IDS:
        assert ":::" not in _sample_by_id(sample_id)["html"], sample_id


def test_directive_samples_render_without_warnings() -> None:
    """The directive demo samples lint clean."""
    for sample_id in DIRECTIVE_SAMPLE_IDS:
        assert _sample_by_id(sample_id)["warnings"] == [], sample_id


def test_directive_samples_text_field_is_rendered_plaintext() -> None:
    """The text field is rendered plaintext, never the authored source."""
    for sample_id in DIRECTIVE_SAMPLE_IDS:
        sample = _sample_by_id(sample_id)
        assert sample["text"] != sample["markdown"], sample_id
        assert ":::" not in sample["text"], sample_id
        assert "<p>" not in sample["text"], sample_id
        assert "<a " not in sample["text"], sample_id
        assert sample["text"].strip(), sample_id


def test_math_diagram_sample_exists_and_renders_without_warnings() -> None:
    """The math/diagram sample is registered with its label and lints clean."""
    sample = _sample_by_id(MATH_DIAGRAM_SAMPLE_ID)
    assert sample["id"] == MATH_DIAGRAM_SAMPLE_ID
    assert sample["label"] == "Math & diagrams"
    assert sample["warnings"] == []


def test_math_diagram_sample_renders_inline_and_display_math() -> None:
    """Inline math keeps its span wrapper and display math its block wrapper."""
    html = _sample_by_id(MATH_DIAGRAM_SAMPLE_ID)["html"]
    assert '<span class="math" role="math"' in html
    assert '<div class="math math-display" role="math"' in html


def test_math_diagram_sample_renders_a_diagram_with_branch_arrows() -> None:
    """The flowchart is a presentation table with glyph arrows and labels."""
    html = _sample_by_id(MATH_DIAGRAM_SAMPLE_ID)["html"]
    assert '<table role="presentation"' in html
    assert "◇ Valid?" in html
    assert "Yes ↓" in html
    assert "No ↓" in html


def test_math_diagram_sample_body_has_no_assets_or_scripts() -> None:
    """The sample body is tables and text only, with no asset elements."""
    html = _sample_by_id(MATH_DIAGRAM_SAMPLE_ID)["html"]
    body = html.split("<body", 1)[1]
    assert "<img" not in html
    assert "<svg" not in html
    assert "<script" not in html
    assert "data:" not in html
    assert "<style" not in body


def test_math_diagram_sample_text_is_readable_math_and_flow() -> None:
    """The plaintext degrades math to Unicode and keeps diagram edges/labels."""
    text = _sample_by_id(MATH_DIAGRAM_SAMPLE_ID)["text"]
    assert "x²" in text
    assert "a/b" in text
    assert "√" in text
    assert "Valid? → Send (Yes)" in text
    assert "Valid? → Fix (No)" in text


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
