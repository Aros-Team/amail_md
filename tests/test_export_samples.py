"""Tests for the playground sample exporter and its committed fixture."""

from __future__ import annotations

import json
import re
import struct
import sys
import zlib
from pathlib import Path
from typing import Any

# scripts/ is not a package; add it so we can import the exporter module.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import export_playground_samples as exporter

from amail_md.core.services.configurer.engine import parse_frontmatter

EXPECTED_IDS = [
    "newsletter",
    "account-activation",
    "banking-code",
    "invoice",
    "bank-statement",
    "password-reset",
    "event-invite",
    "product-launch",
    "gfm-showcase",
    "math",
]

EXPECTED_LABELS = {
    "newsletter": "Newsletter",
    "account-activation": "Account activation",
    "banking-code": "Banking code",
    "invoice": "Invoice",
    "bank-statement": "Bank statement",
    "password-reset": "Password reset",
    "event-invite": "Event invite",
    "product-launch": "Product launch",
    "gfm-showcase": "GFM showcase",
    "math": "Math",
}

EMAIL_TYPE_PALETTES = {
    "newsletter": {"accent_color": "#0F766E", "background_color": "#FAFAF8"},
    "account-activation": {"accent_color": "#2563EB", "background_color": "#F4F7FB"},
    "banking-code": {"accent_color": "#1D4ED8", "background_color": "#F1F5F9"},
    "invoice": {"accent_color": "#B45309", "background_color": "#FFFFFF"},
    "bank-statement": {"accent_color": "#1D4ED8", "background_color": "#F1F5F9"},
    "password-reset": {"accent_color": "#65A30D", "background_color": "#F5F5F4"},
    "event-invite": {"accent_color": "#9F1239", "background_color": "#FBF6F0"},
    "product-launch": {"accent_color": "#E76F51", "background_color": "#F7F4EE"},
}

DIRECTIVE_SAMPLE_IDS = ("gfm-showcase", "product-launch")

LIGHT_SAMPLE_IDS = tuple(EXPECTED_IDS)

TABLE_SAMPLE_IDS = (
    "newsletter",
    "banking-code",
    "invoice",
    "event-invite",
    "product-launch",
    "gfm-showcase",
)

QUOTE_SAMPLE_IDS = (
    "newsletter",
    "product-launch",
    "gfm-showcase",
)

EVENT_SAMPLE_ID = "event-invite"

PASSWORD_SAMPLE_ID = "password-reset"

MATH_SAMPLE_ID = "math"

EMAIL_SAMPLE_IDS = tuple(EMAIL_TYPE_PALETTES)

RESOURCES_ORIGIN = "/amail_md/"

# Relative Markdown source paths; the library resolves them through
# ``resources-origin`` to the GitHub Pages base.
LOCAL_IMAGES = {
    "newsletter": "images/newsletter.jpg",
    "account-activation": "images/account-activation.jpg",
    "password-reset": "images/password-reset.jpg",
    "event-invite": "images/event-invite.jpg",
    "product-launch": "images/product-launch.jpg",
}

RESOLVED_IMAGES = {
    sample_id: f"/amail_md/{path}" for sample_id, path in LOCAL_IMAGES.items()
}

IMAGE_SAMPLE_IDS = tuple(LOCAL_IMAGES)

NO_IMAGE_SAMPLE_IDS = ("invoice",)

IMAGES_DIR = Path(__file__).resolve().parents[1] / "web" / "public" / "images"

BANK_LOGO = "images/northstar-logo.png"

BANK_LOGO_SRC = f"{RESOURCES_ORIGIN}{BANK_LOGO}"

BANK_LOGO_ALT = "Northstar Bank"

BANK_LOGO_SAMPLE_IDS = ("banking-code", "bank-statement")

BANK_LOGO_PATH = IMAGES_DIR / Path(BANK_LOGO).name

BANK_LOGO_DIMENSIONS = (1100, 160)

# The outer content wrapper keeps content_padding; an inner ``::: card`` uses
# the smaller card_padding so the two paddings never stack.
BANK_WRAPPER_STYLE = (
    "border:1px solid #E2E8F0;border-radius:12px;"
    "direction:ltr;font-size:0px;padding:32px;"
)

BANK_CARD_STYLE = (
    "border:1px solid #E2E8F0;border-radius:12px;"
    "direction:ltr;font-size:0px;padding:24px;"
)

BANK_CALLOUT_WARNING = (
    "background:#FFFBEB;background-color:#FFFBEB",
    "border-left:4px solid #B45309",
)

# The info callout uses the neutral background and the bank-blue document accent.
BANK_CALLOUT_INFO = (
    "background:#F8FAFC;background-color:#F8FAFC",
    "border-left:4px solid #1D4ED8",
)

BANKING_CODE_HEADING = "Your sign-in code"

BANK_STATEMENT_HEADING = "February statement"

BANK_STATEMENT_KPI_VALUE_STYLE = (
    "font-size:24px;font-weight:700;line-height:1.2;white-space:nowrap;"
    "letter-spacing:-0.2px;color:#1D4ED8;"
)

BANK_STATEMENT_ACCOUNT_LINE = "Checking •••• 4242 · 1\u201329 February 2026"

# The three KPI tiles replace the old summary table in the statement sample.
BANK_STATEMENT_KPIS = (
    ("Available balance", "$4,905.20"),
    ("Money in", "$3,120.00"),
    ("Money out", "$1,840.35"),
)

# The spending chart follows the KPI tiles: label, value and the bar width as a
# percentage of the series maximum (420).
BANK_STATEMENT_CHART = (
    ("Groceries", "420", "100%"),
    ("Dining", "260", "61.9%"),
    ("Transport", "180", "42.86%"),
    ("Shopping", "340", "80.95%"),
)

# Rendered plaintext lines: round(value / max * 10) blocks, at least one.
BANK_STATEMENT_CHART_BARS = (
    "Groceries: ██████████ 420",
    "Dining: ██████ 260",
    "Transport: ████ 180",
    "Shopping: ████████ 340",
)

# Sparkline series 42, 45, 44, 48, 51, 49, 54 normalized over eight levels.
NEWSLETTER_SPARKLINE_GLYPHS = "▁▃▂▅▆▅█"

NEWSLETTER_SPARKLINE_ARIA = "Sparkline of 42, 45, 44, 48, 51, 49, 54; range 42 to 54"

NEWSLETTER_SPARKLINE_RANGE = "42\u201354"

ACCOUNT_ACTIVATION_STEPS = (
    "Account created",
    "Verify your email",
    "Add your profile",
    "Start writing",
)

# PNG color-type byte value for a truecolour image with an alpha channel.
PNG_COLOR_TYPE_RGBA = 6

BANK_BANNER_PATH = IMAGES_DIR / "northstar-bank-banner.png"

# Contact and legal footer shared by both bank samples.
BANK_FOOTER_LINES = (
    "Northstar Bank · 123 Market Street, Springfield",
    "support@northstar.example",
    "This is an automated service message. Do not reply.",
)

BANK_SUPPORT_HREF = "https://example.com/support"

FIXTURE_PATH = (
    Path(__file__).resolve().parents[1]
    / "web"
    / "src"
    / "data"
    / "samples.generated.json"
)

# Exact email-safe font stacks authored in each sample's frontmatter.
EMAIL_TYPOGRAPHY = {
    "newsletter": {
        "font_family": "Georgia, 'Times New Roman', serif",
        "h1_font_family": "Georgia, 'Times New Roman', serif",
        "h2_font_family": "Georgia, 'Times New Roman', serif",
    },
    "account-activation": {
        "font_family": "Verdana, Geneva, sans-serif",
        "h1_font_family": "'Palatino Linotype', 'Book Antiqua', Palatino, serif",
        "h2_font_family": "'Palatino Linotype', Palatino, serif",
    },
    "banking-code": {
        "font_family": "Tahoma, Verdana, 'Segoe UI', sans-serif",
        "h1_font_family": "Verdana, Geneva, sans-serif",
        "h2_font_family": "Verdana, Geneva, sans-serif",
    },
    "invoice": {
        "font_family": "'Courier New', Courier, monospace",
        "h1_font_family": "Verdana, Geneva, sans-serif",
        "h2_font_family": "Verdana, Geneva, sans-serif",
    },
    "bank-statement": {
        "font_family": "Tahoma, Verdana, 'Segoe UI', sans-serif",
        "h1_font_family": "Verdana, Geneva, sans-serif",
        "h2_font_family": "Verdana, Geneva, sans-serif",
    },
    "password-reset": {
        "font_family": "Tahoma, Verdana, 'Segoe UI', sans-serif",
        "h1_font_family": "'Lucida Sans Unicode', 'Lucida Grande', Geneva, sans-serif",
        "h2_font_family": "Tahoma, Verdana, sans-serif",
    },
    "event-invite": {
        "font_family": "'Palatino Linotype', 'Book Antiqua', Palatino, serif",
        "h1_font_family": "'Times New Roman', Times, serif",
        "h2_font_family": "'Palatino Linotype', Palatino, serif",
    },
    "product-launch": {
        "font_family": "'Trebuchet MS', Helvetica, Arial, sans-serif",
        "h1_font_family": "'Arial Black', 'Arial Bold', Arial, sans-serif",
        "h2_font_family": "'Trebuchet MS', Helvetica, sans-serif",
    },
    "gfm-showcase": {
        "font_family": "'Courier New', Courier, monospace",
        "h1_font_family": "'Trebuchet MS', Helvetica, sans-serif",
        "h2_font_family": "'Trebuchet MS', Helvetica, sans-serif",
    },
    "math": {
        "font_family": "Georgia, 'Times New Roman', serif",
        "h1_font_family": "Georgia, 'Times New Roman', serif",
        "h2_font_family": "Georgia, 'Times New Roman', serif",
    },
}

CONTRASTING_PAIR_IDS = (
    "account-activation",
    "event-invite",
    "password-reset",
    "product-launch",
)

IMAGE_TAG = re.compile(r"<img\b[^>]*>", re.IGNORECASE)

IMAGE_ALT = re.compile(r'\balt="([^"]*)"', re.IGNORECASE)

IMAGE_SRC = re.compile(r'\bsrc="([^"]*)"', re.IGNORECASE)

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
    "surface_color",
    "text_color",
    "muted_color",
    "heading_color",
    "border_color",
    "code_background",
    "quote_background",
    "quote_border_color",
    "accent_color",
    "h1_size",
    "border_radius",
    "content_width",
    "resources-origin",
}

BANKING_LIGHT_TOKENS = {
    "background_color": "#F1F5F9",
    "surface_color": "#FFFFFF",
    "text_color": "#0F172A",
    "heading_color": "#0F172A",
    "muted_color": "#64748B",
    "border_color": "#E2E8F0",
    "code_background": "#F1F5F9",
    "h1_size": "28px",
    "border_radius": "10px",
    "content_width": "560px",
}

BANK_STATEMENT_TOKENS = {
    "background_color": "#F1F5F9",
    "surface_color": "#FFFFFF",
    "text_color": "#0F172A",
    "heading_color": "#0F172A",
    "muted_color": "#64748B",
    "border_color": "#E2E8F0",
    "accent_color": "#1D4ED8",
    "h1_size": "28px",
    "border_radius": "10px",
    "content_width": "600px",
}


def _sample_by_id(sample_id: str) -> dict[str, Any]:
    """Return the freshly rendered sample entry for ``sample_id``."""
    for sample in exporter.build_payload()["samples"]:
        if sample["id"] == sample_id:
            return sample
    raise AssertionError(f"missing sample {sample_id}")


def _committed_payload() -> dict[str, Any]:
    """Return the committed fixture payload."""
    return json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def _decode_rgba_png(
    path: Path,
) -> tuple[int, int, list[list[tuple[int, int, int, int]]]]:
    """Decode a non-interlaced 8-bit RGBA PNG into rows of RGBA tuples."""
    data = path.read_bytes()
    width, height = struct.unpack(">II", data[16:24])
    assert data[24] == 8, "expected 8-bit depth"
    assert data[25] == PNG_COLOR_TYPE_RGBA, "expected an RGBA canvas"
    pos = 8
    idat = b""
    while pos < len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        chunk_type = data[pos + 4 : pos + 8]
        chunk = data[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if chunk_type == b"IDAT":
            idat += chunk
    raw = zlib.decompress(idat)
    stride = width * 4
    previous = bytearray(stride)
    rows: list[list[tuple[int, int, int, int]]] = []
    offset = 0
    for _ in range(height):
        filter_type = raw[offset]
        offset += 1
        line = bytearray(raw[offset : offset + stride])
        offset += stride
        for index in range(stride):
            left = line[index - 4] if index >= 4 else 0
            up = previous[index]
            up_left = previous[index - 4] if index >= 4 else 0
            if filter_type == 1:
                line[index] = (line[index] + left) & 0xFF
            elif filter_type == 2:
                line[index] = (line[index] + up) & 0xFF
            elif filter_type == 3:
                line[index] = (line[index] + (left + up) // 2) & 0xFF
            elif filter_type == 4:
                line[index] = (line[index] + _paeth_predictor(left, up, up_left)) & 0xFF
        rows.append(
            [
                tuple(line[x * 4 : x * 4 + 4])  # type: ignore[misc]
                for x in range(width)
            ]
        )
        previous = line
    return width, height, rows


def _paeth_predictor(left: int, up: int, up_left: int) -> int:
    """Return the PNG Paeth predictor for one byte."""
    estimate = left + up - up_left
    distance_left = abs(estimate - left)
    distance_up = abs(estimate - up)
    distance_up_left = abs(estimate - up_left)
    if distance_left <= distance_up and distance_left <= distance_up_left:
        return left
    if distance_up <= distance_up_left:
        return up
    return up_left


def _rendered_image_tags(sample_id: str) -> list[str]:
    """Return the raw ``<img>`` tags rendered for ``sample_id``."""
    return IMAGE_TAG.findall(_sample_by_id(sample_id)["html"])


def _image_tag_with_src(sample_id: str, src: str) -> str | None:
    """Return the rendered ``<img>`` tag for ``sample_id`` with ``src``."""
    for tag in _rendered_image_tags(sample_id):
        match = IMAGE_SRC.search(tag)
        if match is not None and match.group(1) == src:
            return tag
    return None


def _button_pattern(text: str) -> re.Pattern[str]:
    """Return a pattern matching an inline-block button anchor with ``text``."""
    return re.compile(
        r'<a [^>]*style="display:inline-block;[^"]*"[^>]*>' + re.escape(text) + r"</a>"
    )


def test_exporter_exposes_the_documented_functions() -> None:
    """The exporter module must expose build, render, write and main."""
    for name in ("build_payload", "render_sample", "write_payload", "main"):
        assert callable(getattr(exporter, name)), name


def test_build_payload_is_deterministic() -> None:
    """Two builds from the same sources must be equal."""
    assert exporter.build_payload() == exporter.build_payload()


def test_build_payload_lists_the_ten_samples_in_fixed_order() -> None:
    """The payload has schema version 1 and the fixed curated order."""
    payload = exporter.build_payload()
    assert payload["schemaVersion"] == 1
    assert [sample["id"] for sample in payload["samples"]] == EXPECTED_IDS
    assert "blank" not in [sample["id"] for sample in payload["samples"]]


def test_build_payload_uses_the_approved_labels() -> None:
    """Every sample id carries its documented selector label."""
    labels = {
        sample["id"]: sample["label"] for sample in exporter.build_payload()["samples"]
    }
    assert labels == EXPECTED_LABELS


def test_email_type_samples_use_the_approved_palettes() -> None:
    """Each email type renders with its approved accent and background."""
    for sample_id, palette in EMAIL_TYPE_PALETTES.items():
        meta = _sample_by_id(sample_id)["meta"]
        assert meta["accent_color"] == palette["accent_color"], sample_id
        assert meta["background_color"] == palette["background_color"], sample_id


def test_email_type_samples_span_distinct_palettes() -> None:
    """The eight email types use at least five accents and five backgrounds."""
    metas = [_sample_by_id(sample_id)["meta"] for sample_id in EMAIL_TYPE_PALETTES]
    accents = {str(meta["accent_color"]).upper() for meta in metas}
    backgrounds = {str(meta["background_color"]).upper() for meta in metas}
    assert len(accents) >= 5
    assert len(backgrounds) >= 5


def test_light_samples_render_a_white_content_card() -> None:
    """Every light sample puts a white card on its tinted page."""
    for sample_id in LIGHT_SAMPLE_IDS:
        meta = _sample_by_id(sample_id)["meta"]
        assert meta["surface_color"] == "#FFFFFF", sample_id


def test_banking_code_keeps_its_light_card_border_and_code_surface() -> None:
    """The sample puts a white card on slate with a matching code surface."""
    meta = _sample_by_id("banking-code")["meta"]
    assert meta["background_color"] == "#F1F5F9"
    assert meta["surface_color"] == "#FFFFFF"
    assert meta["border_color"] == "#E2E8F0"
    assert meta["code_background"] == "#F1F5F9"


def test_banking_code_sets_the_light_bank_tokens() -> None:
    """Every banking-code ink, callout and layout token is the light value."""
    meta = _sample_by_id("banking-code")["meta"]
    for key, value in BANKING_LIGHT_TOKENS.items():
        assert meta[key] == value, key


def test_banking_code_renders_the_short_heading_in_dark_ink() -> None:
    """The short h1 uses the slate heading ink and the compact 28px size."""
    html = _sample_by_id("banking-code")["html"]
    heading = (
        "font-size:28px;font-weight:bold;line-height:1.25;"
        "text-align:left;color:#0F172A;"
    )
    assert heading in html
    assert f">{BANKING_CODE_HEADING}</h1>" in html


def test_banking_code_wraps_the_code_box_and_expiry_in_a_card() -> None:
    """A card section with card padding encloses the code table and expiry."""
    html = _sample_by_id("banking-code")["html"]
    assert html.count(BANK_WRAPPER_STYLE) == 1
    assert html.count(BANK_CARD_STYLE) == 1
    wrapper = html.index(BANK_WRAPPER_STYLE)
    card = html.index(BANK_CARD_STYLE)
    code = html.index("<strong>482 913</strong>")
    expiry = html.index("The code expires in 10 minutes")
    assert wrapper < card < code < expiry


def test_banking_code_renders_the_warning_callout_not_a_blockquote() -> None:
    """The security copy is a #FFFBEB warning callout with a #B45309 border."""
    html = _sample_by_id("banking-code")["html"]
    background, border = BANK_CALLOUT_WARNING
    assert background in html
    assert border in html
    assert html.index(border) < html.index("Security check:")
    assert "Security check:" in html
    assert "<blockquote" not in html


def test_invoice_heading_uses_the_compact_h1_size() -> None:
    """The invoice title drops to 28px so the number never wraps mid-token."""
    sample = _sample_by_id("invoice")
    assert sample["meta"]["h1_size"] == "28px"
    heading = (
        "font-size:28px;font-weight:bold;line-height:1.25;"
        "text-align:left;color:#111827;"
    )
    assert heading in sample["html"]
    assert ">Invoice #INV-2041</h1>" in sample["html"]


def test_email_samples_use_self_hosted_hero_images_with_alt() -> None:
    """Every hero sample renders its local image with a descriptive alt."""
    for sample_id, expected_src in RESOLVED_IMAGES.items():
        tags = _rendered_image_tags(sample_id)
        hero = next((tag for tag in tags if f'src="{expected_src}"' in tag), None)
        assert hero is not None, sample_id
        alt = IMAGE_ALT.search(hero)
        src = IMAGE_SRC.search(hero)
        assert alt is not None, sample_id
        assert alt.group(1).strip(), sample_id
        assert src is not None and src.group(1) == expected_src, sample_id


def test_email_samples_resolve_images_through_resources_origin() -> None:
    """Each hero sample exposes the Pages base as its resources origin."""
    for sample_id in IMAGE_SAMPLE_IDS:
        meta = _sample_by_id(sample_id)["meta"]
        assert meta["resources_origin"] == RESOURCES_ORIGIN, sample_id


def test_invoice_without_images_does_not_set_a_resources_origin() -> None:
    """The image-less invoice ships no needless Pages base override."""
    for sample_id in NO_IMAGE_SAMPLE_IDS:
        meta = _sample_by_id(sample_id)["meta"]
        assert meta["resources_origin"] is None, sample_id


def test_email_samples_have_no_external_unsplash_urls() -> None:
    """The demo no longer hotlinks Unsplash from any rendered HTML."""
    for sample in exporter.build_payload()["samples"]:
        assert "images.unsplash.com" not in sample["html"], sample["id"]
        assert "images.unsplash.com" not in sample["markdown"], sample["id"]


def test_email_sample_images_exist_on_disk_and_are_non_empty() -> None:
    """The five committed hero JPEGs exist and are non-empty."""
    for sample_id, relative in LOCAL_IMAGES.items():
        path = IMAGES_DIR / Path(relative).name
        assert path.is_file(), sample_id
        assert path.stat().st_size > 0, sample_id


def test_bank_samples_render_the_northstar_logo() -> None:
    """Both bank samples open with the self-hosted logo lockup and its alt."""
    for sample_id in BANK_LOGO_SAMPLE_IDS:
        tag = _image_tag_with_src(sample_id, BANK_LOGO_SRC)
        assert tag is not None, sample_id
        alt = IMAGE_ALT.search(tag)
        assert alt is not None, sample_id
        assert alt.group(1) == BANK_LOGO_ALT, sample_id


def test_bank_samples_resolve_the_logo_through_resources_origin() -> None:
    """Both bank samples expose the Pages base so the logo resolves."""
    for sample_id in BANK_LOGO_SAMPLE_IDS:
        meta = _sample_by_id(sample_id)["meta"]
        assert meta["resources_origin"] == RESOURCES_ORIGIN, sample_id


def test_northstar_logo_exists_on_disk_as_rgba_with_dimensions() -> None:
    """The committed logo is a non-empty RGBA PNG with the documented size."""
    assert BANK_LOGO_PATH.is_file(), BANK_LOGO_PATH
    data = BANK_LOGO_PATH.read_bytes()
    assert data.startswith(b"\x89PNG\r\n\x1a\n"), BANK_LOGO_PATH
    assert len(data) > 1024, BANK_LOGO_PATH
    width, height = struct.unpack(">II", data[16:24])
    assert (width, height) == BANK_LOGO_DIMENSIONS
    assert data[24] == 8, "expected 8-bit depth"
    assert data[25] == PNG_COLOR_TYPE_RGBA, "expected an RGBA canvas"


def test_northstar_logo_has_transparent_edges_and_no_background_box() -> None:
    """The wordmark sits on a transparent canvas, never a navy banner block."""
    width, height, rows = _decode_rgba_png(BANK_LOGO_PATH)
    assert (width, height) == BANK_LOGO_DIMENSIONS
    corners = (
        (0, 0),
        (width - 1, 0),
        (0, height - 1),
        (width - 1, height - 1),
    )
    for x, y in corners:
        assert rows[y][x][3] == 0, (x, y)
    # The old banner filled the left 640x160; the new mark leaves these gaps empty.
    for x, y in ((300, 20), (900, 80), (650, 120)):
        assert rows[y][x][3] == 0, (x, y)
    opaque = sum(1 for row in rows for rgba in row if rgba[3] > 0)
    assert opaque > 3000
    assert opaque < width * height * 0.25
    colors = {rgba[:3] for row in rows for rgba in row if rgba[3] == 255}
    assert (0x0B, 0x1B, 0x33) in colors, "navy NORTHSTAR wordmark"
    assert (0xC8, 0xA2, 0x4A) in colors, "gold mark and BANK line"


def test_northstar_banner_is_gone() -> None:
    """The old full-width banner and every reference to it are removed."""
    assert not BANK_BANNER_PATH.exists(), BANK_BANNER_PATH
    for sample in exporter.build_payload()["samples"]:
        assert "northstar-bank-banner" not in sample["markdown"], sample["id"]
        assert "northstar-bank-banner" not in sample["html"], sample["id"]
        assert "northstar-bank-banner" not in sample["text"], sample["id"]


def test_bank_samples_mention_northstar_bank_in_html_and_text() -> None:
    """Every bank sample names the fictional bank in its HTML and plaintext."""
    for sample_id in BANK_LOGO_SAMPLE_IDS:
        sample = _sample_by_id(sample_id)
        assert BANK_LOGO_ALT in sample["html"], sample_id
        assert BANK_LOGO_ALT in sample["text"], sample_id


def test_bank_samples_share_the_contact_and_legal_footer() -> None:
    """Both bank sources, HTML and text carry every footer line."""
    for sample_id in BANK_LOGO_SAMPLE_IDS:
        sample = _sample_by_id(sample_id)
        for line in BANK_FOOTER_LINES:
            assert line in sample["markdown"], (sample_id, line)
            assert line in sample["html"], (sample_id, line)
            assert line in sample["text"], (sample_id, line)


def test_bank_samples_link_the_support_address_to_the_support_page() -> None:
    """The support address links to the support page in HTML and text."""
    for sample_id in BANK_LOGO_SAMPLE_IDS:
        sample = _sample_by_id(sample_id)
        assert f'href="{BANK_SUPPORT_HREF}"' in sample["html"], sample_id
        assert BANK_SUPPORT_HREF in sample["text"], sample_id


def test_bank_samples_have_no_external_logo_url() -> None:
    """The logo and every bank image are self-hosted, never external."""
    for sample_id in BANK_LOGO_SAMPLE_IDS:
        for tag in _rendered_image_tags(sample_id):
            match = IMAGE_SRC.search(tag)
            assert match is not None, sample_id
            src = match.group(1)
            assert src.startswith(RESOURCES_ORIGIN), (sample_id, src)
            assert "http" not in src.lower(), (sample_id, src)


def test_email_samples_use_their_exact_font_pairs() -> None:
    """Every sample resolves the body and heading stacks in its table row."""
    for sample_id, expected in EMAIL_TYPOGRAPHY.items():
        meta = _sample_by_id(sample_id)["meta"]
        for key, value in expected.items():
            assert meta[key] == value, (sample_id, key)


def test_email_samples_span_distinct_body_and_heading_families() -> None:
    """The sample set shows at least five body and five heading families."""
    metas = [_sample_by_id(sample_id)["meta"] for sample_id in EMAIL_TYPOGRAPHY]
    assert len({meta["font_family"] for meta in metas}) >= 5
    assert len({meta["h1_font_family"] for meta in metas}) >= 5


def test_contrasting_pair_samples_change_h1_from_h2() -> None:
    """Samples with a split heading pair render different h1 and h2 stacks."""
    for sample_id in CONTRASTING_PAIR_IDS:
        meta = _sample_by_id(sample_id)["meta"]
        assert meta["h1_font_family"] != meta["h2_font_family"], sample_id


def test_newsletter_renders_image_two_columns_and_a_table() -> None:
    """The digest combines a hero, two-column cards and a metrics table."""
    html = _sample_by_id("newsletter")["html"]
    assert f'src="{RESOLVED_IMAGES["newsletter"]}"' in html
    assert html.count('class="mj-outlook-group-fix mj-column-per-50"') == 2
    assert "<th" in html


def test_account_activation_renders_a_single_column_with_a_button() -> None:
    """The activation email is one centered column with no table or split."""
    html = _sample_by_id("account-activation")["html"]
    assert f'src="{RESOLVED_IMAGES["account-activation"]}"' in html
    assert _button_pattern("Verify email").search(html)
    assert "<th" not in html
    assert "mj-column-per-50" not in html


def test_account_activation_renders_a_step_tracker_before_the_cta() -> None:
    """The activation email shows done/current/pending steps before the CTA."""
    sample = _sample_by_id("account-activation")
    html = sample["html"]
    assert 'aria-label="Done">✓</span>' in html
    assert 'aria-label="Current">→</span>' in html
    assert 'aria-label="Pending">○</span>' in html
    for text in ACCOUNT_ACTIVATION_STEPS:
        assert text in html, text
    assert html.index("Account created") < html.index("Verify email")
    assert "[x] Account created" in sample["text"]
    assert "[→] Verify your email" in sample["text"]
    assert "[ ] Start writing" in sample["text"]
    assert sample["warnings"] == []


def test_banking_code_renders_a_centered_code_box_without_a_fence() -> None:
    """The code is a centered table header cell, not a pre/code block."""
    sample = _sample_by_id("banking-code")
    html = sample["html"]
    assert sample["meta"]["background_color"] == "#F1F5F9"
    assert "<th" in html
    assert "<strong>482 913</strong>" in html
    assert "text-align:center" in html
    assert "<pre><code>" not in html
    assert "<code>" not in html
    assert "mj-column-per-50" not in html
    assert _image_tag_with_src("banking-code", BANK_LOGO_SRC) is not None


def test_banking_code_warning_renders_plain_security_copy() -> None:
    """The security blockquote is plain prose with no emphasis markers."""
    sample = _sample_by_id("banking-code")
    assert "Security check:" in sample["html"]
    assert "Security check:" in sample["text"]
    assert "**" not in sample["html"]


def test_invoice_renders_two_columns_a_table_and_a_download_button() -> None:
    """The invoice pairs a Bill to / Payment split with a right-aligned table."""
    html = _sample_by_id("invoice")["html"]
    assert html.count('class="mj-outlook-group-fix mj-column-per-50"') == 2
    assert "<th" in html
    assert "text-align:right" in html
    assert _button_pattern("Download invoice").search(html)
    assert "<img" not in html


def test_bank_statement_is_a_notification_not_a_transaction_dump() -> None:
    """The statement shows account/period text, three KPI tiles and one CTA."""
    sample = _sample_by_id("bank-statement")
    html = sample["html"]
    assert f">{BANK_STATEMENT_HEADING}</h1>" in html
    assert "mj-column-per-50" not in html
    assert BANK_STATEMENT_ACCOUNT_LINE in html
    # Three KPI tiles replace the old summary table.
    assert html.count(BANK_STATEMENT_KPI_VALUE_STYLE) == 3
    kpi_region = html[
        html.index(BANK_STATEMENT_ACCOUNT_LINE) : html.index("Spending by category")
    ]
    tile_style = "background:#F9FAFB;border:1px solid #E2E8F0;border-radius:10px;"
    assert kpi_region.count(tile_style) == 3
    assert html.count("border-radius:10px;padding:12px;") == 3
    for label, value in BANK_STATEMENT_KPIS:
        assert f">{label}</div>" in html, label
        assert value in html, value
    assert ">Account</th>" not in html
    assert ">Statement period</th>" not in html
    assert ">Closing balance</th>" not in html
    assert _button_pattern("View statement").search(html)
    assert len(re.findall(r"<a [^>]*padding:14px", html)) == 1
    assert ">Transactions</h2>" not in html
    assert ">Date</th>" not in html
    assert ">Description</th>" not in html
    assert ">Grocery market</td>" not in html
    assert ">Payroll deposit</td>" not in html
    assert _image_tag_with_src("bank-statement", BANK_LOGO_SRC) is not None
    assert sample["warnings"] == []


def test_bank_statement_kpis_sit_directly_on_the_wrapper_with_an_info_callout() -> None:
    """The KPI tiles sit directly on the wrapper, with no nested card."""
    html = _sample_by_id("bank-statement")["html"]
    assert html.count(BANK_WRAPPER_STYLE) == 1
    assert html.count(BANK_CARD_STYLE) == 0
    background, border = BANK_CALLOUT_INFO
    assert background in html
    assert border in html
    wrapper = html.index(BANK_WRAPPER_STYLE)
    account = html.index(BANK_STATEMENT_ACCOUNT_LINE)
    closing = html.index(BANK_STATEMENT_KPIS[0][1])
    assert wrapper < account < closing < html.index(border)
    assert "If you see an entry you don't recognize" in html
    assert "<blockquote" not in html


def test_bank_statement_sets_the_light_bank_tokens() -> None:
    """Every statement palette and layout token is the documented value."""
    meta = _sample_by_id("bank-statement")["meta"]
    for key, value in BANK_STATEMENT_TOKENS.items():
        assert meta[key] == value, key


def test_bank_statement_chart_renders_proportional_category_bars() -> None:
    """The spending section renders four accent bars scaled to the maximum."""
    html = _sample_by_id("bank-statement")["html"]
    assert ">Spending by category</h2>" in html
    chart_html = html[html.index("Spending by category") : html.index("View statement")]
    # The outer table and the four bars share the same border-collapse style.
    bar_widths = re.findall(r"border-collapse:collapse;width:([0-9.]+%)", chart_html)
    assert bar_widths[0] == "100%"
    assert bar_widths[1:] == [width for _, _, width in BANK_STATEMENT_CHART]
    assert chart_html.count("background:#1D4ED8;height:10px") == 4
    labels = [label for label, _, _ in BANK_STATEMENT_CHART]
    positions = [chart_html.index(f">{label}</td>") for label in labels]
    assert positions == sorted(positions)
    for label, value, _ in BANK_STATEMENT_CHART:
        assert f">{label}</td>" in chart_html, label
        assert f">{value}</td>" in chart_html, value
    # The chart is an HTML table, never an image or SVG.
    assert "<img" not in chart_html
    assert "<svg" not in chart_html


def test_bank_statement_chart_plaintext_draws_proportional_blocks() -> None:
    """The statement plaintext repeats the chart with proportional block bars."""
    text = _sample_by_id("bank-statement")["text"]
    assert "Spending by category" in text
    for line in BANK_STATEMENT_CHART_BARS:
        assert line in text, line


def test_newsletter_sparkline_renders_glyphs_range_and_accessible_text() -> None:
    """The trend renders the normalized glyphs, the range and an aria label."""
    html = _sample_by_id("newsletter")["html"]
    assert ">Open rate trend</h2>" in html
    assert NEWSLETTER_SPARKLINE_GLYPHS in html
    assert f'role="img" aria-label="{NEWSLETTER_SPARKLINE_ARIA}"' in html
    assert f">{NEWSLETTER_SPARKLINE_RANGE}</span>" in html
    assert html.index("This month by the numbers") < html.index("Open rate trend")
    assert html.index("Open rate trend") < html.index("Read the changelog")
    # The sparkline is glyphs, never an image, SVG or canvas.
    assert "<svg" not in html
    assert "<canvas" not in html


def test_newsletter_sparkline_plaintext_matches_the_html_glyphs() -> None:
    """The newsletter plaintext carries the same glyph run plus the range."""
    text = _sample_by_id("newsletter")["text"]
    assert f"{NEWSLETTER_SPARKLINE_GLYPHS} {NEWSLETTER_SPARKLINE_RANGE}" in text


def test_chart_and_sparkline_samples_render_clean_without_assets_or_markers() -> None:
    """Both demo samples lint clean and leak no ``:::`` or vector chart asset."""
    for sample_id in ("bank-statement", "newsletter"):
        sample = _sample_by_id(sample_id)
        assert sample["warnings"] == [], sample_id
        assert ":::" not in sample["html"], sample_id
        assert ":::" not in sample["text"], sample_id
        assert "<svg" not in sample["html"], sample_id
        assert "<canvas" not in sample["html"], sample_id


def test_committed_fixture_includes_the_chart_and_sparkline() -> None:
    """The committed fixture carries the new chart labels and sparkline glyphs."""
    samples = {sample["id"]: sample for sample in _committed_payload()["samples"]}
    bank_html = samples["bank-statement"]["html"]
    for label, _, _ in BANK_STATEMENT_CHART:
        assert f">{label}</td>" in bank_html, label
    assert NEWSLETTER_SPARKLINE_GLYPHS in samples["newsletter"]["html"]


def test_product_launch_renders_image_columns_and_a_table() -> None:
    """The launch email combines a hero, benefit columns and a feature table."""
    html = _sample_by_id("product-launch")["html"]
    assert f'src="{RESOLVED_IMAGES["product-launch"]}"' in html
    assert html.count('class="mj-outlook-group-fix mj-column-per-50"') == 2
    assert "<th" in html
    assert _button_pattern("Try the editor").search(html)
    assert "Read the announcement" in html


def test_product_launch_renders_a_five_star_rating_before_the_ctas() -> None:
    """The launch email shows accessible five-star text and glyphs before CTAs."""
    sample = _sample_by_id("product-launch")
    html = sample["html"]
    assert 'aria-label="5 out of 5"' in html
    assert html.count("★") == 5
    assert "☆" not in html
    assert "5 out of 5" in html
    assert html.index('aria-label="5 out of 5"') < html.index("Try the editor")
    assert "★★★★★ (5/5)" in sample["text"]
    assert sample["warnings"] == []


def test_event_invite_renders_image_columns_an_agenda_table_and_rsvp() -> None:
    """The invitation renders a hero, When/Where columns and an RSVP action."""
    html = _sample_by_id(EVENT_SAMPLE_ID)["html"]
    assert f'src="{RESOLVED_IMAGES[EVENT_SAMPLE_ID]}"' in html
    assert html.count('class="mj-outlook-group-fix mj-column-per-50"') == 2
    assert "<th" in html
    assert _button_pattern("RSVP").search(html)


def test_password_reset_renders_a_button_and_a_hero_image() -> None:
    """The security email keeps its reset action, hero image and flat layout."""
    html = _sample_by_id(PASSWORD_SAMPLE_ID)["html"]
    assert f'src="{RESOLVED_IMAGES[PASSWORD_SAMPLE_ID]}"' in html
    assert _button_pattern("Reset password").search(html)
    assert "<th" not in html
    assert "mj-column-per-50" not in html


def test_email_samples_render_clean_without_container_markers() -> None:
    """Every email lints clean and leaks no authored ``:::`` container marker."""
    for sample_id in EMAIL_SAMPLE_IDS:
        sample = _sample_by_id(sample_id)
        assert sample["warnings"] == [], sample_id
        assert ":::" not in sample["html"], sample_id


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


def test_no_sample_renders_literal_markdown_emphasis() -> None:
    """Curated copy never leaks ``**`` emphasis markers into rendered HTML."""
    for sample in exporter.build_payload()["samples"]:
        assert "**" not in sample["html"], sample["id"]


def test_no_sample_renders_a_literal_container_block() -> None:
    """Unsupported container markers must not leak into rendered paragraphs."""
    for sample in exporter.build_payload()["samples"]:
        html = sample["html"]
        assert "<p>::: spacer" not in html, sample["id"]
        assert "<p>::: columns" not in html, sample["id"]
        assert "<p>::: column" not in html, sample["id"]
        assert "<p>::: card" not in html, sample["id"]
        assert "<p>::: callout" not in html, sample["id"]
        assert "<p>::: kpis" not in html, sample["id"]
        assert "<p>::: steps" not in html, sample["id"]
        assert "<p>::: rating" not in html, sample["id"]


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


def test_math_sample_exists_and_renders_without_warnings() -> None:
    """The math sample is registered with its label and lints clean."""
    sample = _sample_by_id(MATH_SAMPLE_ID)
    assert sample["id"] == MATH_SAMPLE_ID
    assert sample["label"] == "Math"
    assert sample["warnings"] == []


def test_math_sample_renders_inline_and_display_math() -> None:
    """Inline math keeps its span wrapper and display math its block wrapper."""
    html = _sample_by_id(MATH_SAMPLE_ID)["html"]
    assert '<span class="math" role="math"' in html
    assert '<div class="math math-display" role="math"' in html


def test_math_sample_has_no_diagram_source() -> None:
    """The sample demonstrates math only; the Mermaid demo is gone."""
    markdown = _sample_by_id(MATH_SAMPLE_ID)["markdown"]
    assert "mermaid" not in markdown.lower()
    assert "flowchart" not in markdown.lower()


def test_math_sample_body_has_no_assets_or_scripts() -> None:
    """The sample body is tables and text only, with no asset elements."""
    html = _sample_by_id(MATH_SAMPLE_ID)["html"]
    body = html.split("<body", 1)[1]
    assert "<img" not in html
    assert "<svg" not in html
    assert "<script" not in html
    assert "data:" not in html
    assert "<style" not in body


def test_math_sample_text_is_readable_math() -> None:
    """The plaintext degrades math to Unicode without source syntax."""
    text = _sample_by_id(MATH_SAMPLE_ID)["text"]
    assert "x²" in text
    assert "a/b" in text
    assert "√" in text
    assert "$" not in text


def test_event_invite_sample_renders_with_rsvp_and_agenda() -> None:
    """The invitation sample is complete, lints clean and offers an RSVP."""
    sample = _sample_by_id(EVENT_SAMPLE_ID)
    assert sample["label"] == "Event invite"
    assert sample["warnings"] == []
    assert "RSVP" in sample["html"]
    assert "Agenda" in sample["markdown"]
    assert "Thursday" in sample["markdown"]
    assert "https://" in sample["markdown"]


def test_password_reset_sample_renders_with_expiry_and_safety_note() -> None:
    """The security sample lints clean and states its expiry and safety note."""
    sample = _sample_by_id(PASSWORD_SAMPLE_ID)
    assert sample["label"] == "Password reset"
    assert sample["warnings"] == []
    assert "expires" in sample["html"].lower()
    assert "didn't request this" in sample["html"]
    assert "Reset password" in sample["html"]
    assert "https://" in sample["markdown"]


def test_every_sample_markdown_has_theme_only_frontmatter() -> None:
    """Each sample opens with valid frontmatter limited to theme keys."""
    for sample in exporter.build_payload()["samples"]:
        frontmatter = parse_frontmatter(sample["markdown"])
        assert frontmatter.line_offset > 0, sample["id"]
        assert frontmatter.config is not None, sample["id"]
        assert set(frontmatter.config) <= THEME_KEYS, sample["id"]
        assert str(frontmatter.config["accent_color"]).startswith("#"), sample["id"]
        assert str(frontmatter.config["background_color"]).startswith("#"), sample["id"]


def test_generated_file_matches_a_fresh_payload(tmp_path: Path) -> None:
    """The committed fixture must equal a freshly exported payload."""
    fresh = tmp_path / "fresh.json"
    exporter.write_payload(exporter.build_payload(), fresh)
    assert fresh.read_bytes() == exporter.DEFAULT_OUT.read_bytes()


def test_committed_fixture_renders_the_theme_v2_card() -> None:
    """Every committed sample carries the bordered, rounded content card."""
    for sample in _committed_payload()["samples"]:
        html = sample["html"]
        assert "border-radius:12px" in html, sample["id"]
        assert "border:1px solid" in html, sample["id"]


def test_committed_fixture_renders_the_theme_v2_typography() -> None:
    """Every committed sample uses the 17px body and the intended h1 scale."""
    compact_h1 = {"banking-code", "invoice", "bank-statement"}
    for sample in _committed_payload()["samples"]:
        html = sample["html"]
        assert "font-size:17px" in html, sample["id"]
        compact = sample["id"] in compact_h1
        expected_h1 = "font-size:28px" if compact else "font-size:30px"
        assert expected_h1 in html, sample["id"]


def test_committed_fixture_renders_the_table_header_background() -> None:
    """Committed table samples paint their header row with the v2 tint."""
    samples = {sample["id"]: sample for sample in _committed_payload()["samples"]}
    for sample_id in TABLE_SAMPLE_IDS:
        assert "background:#F9FAFB" in samples[sample_id]["html"], sample_id


def test_committed_fixture_renders_semibold_table_headers() -> None:
    """Committed table samples keep the 600-weight header cells."""
    samples = {sample["id"]: sample for sample in _committed_payload()["samples"]}
    for sample_id in TABLE_SAMPLE_IDS:
        assert "font-weight:600" in samples[sample_id]["html"], sample_id


def test_committed_fixture_renders_the_quote_callout() -> None:
    """Committed quote samples render the v2 left-bordered callout."""
    samples = {sample["id"]: sample for sample in _committed_payload()["samples"]}
    for sample_id in QUOTE_SAMPLE_IDS:
        assert "border-left:4px solid" in samples[sample_id]["html"], sample_id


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
