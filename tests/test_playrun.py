"""
Tests for the playrun FastAPI playground.

The playground exposes the library over HTTP: ``POST /render`` converts Markdown
to email-safe HTML and ``GET /health`` reports liveness. These tests pin the
HTTP contract and the optional-dependency boundary: importing ``amail_md`` must
not pull ``fastapi`` into the process, while importing ``playrun.app`` does.

Test naming: test_<unit>_<behavior>_<condition>.
AAA pattern: Arrange → Act → Assert.
"""

import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from playrun.app import allowed_origins_from_env, app, create_app

client = TestClient(app)

CORS_ORIGIN = "https://playground.test"
cors_client = TestClient(create_app([CORS_ORIGIN]))


def test_health_returns_ok_payload() -> None:
    """GET /health reports the exact liveness payload."""
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_render_returns_html_when_markdown_valid() -> None:
    """POST /render converts the Markdown body into email HTML."""
    response = client.post(
        "/render",
        json={"markdown": "# Hello playrun\n\nThis is a test email.\n"},
    )

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"html", "text", "meta", "warnings"}
    assert "<h1>Hello playrun</h1>" in body["html"]
    assert "<p>This is a test email.</p>" in body["html"]
    assert body["text"] == "# Hello playrun\n\nThis is a test email.\n"
    assert body["meta"]["accent_color"] == "#2563eb"
    assert body["warnings"] == []


def test_render_returns_json_warnings_when_markdown_has_findings() -> None:
    """POST /render serializes lint findings into plain JSON objects."""
    response = client.post("/render", json={"markdown": "[relative](/page)\n"})

    assert response.status_code == 200
    warnings = response.json()["warnings"]
    assert len(warnings) == 1
    assert warnings[0]["code"] == "LINK_RELATIVE_URL"
    assert warnings[0]["severity"] == "warning"
    assert isinstance(warnings[0]["line"], int)


def test_render_returns_400_when_markdown_empty() -> None:
    """POST /render rejects empty Markdown with 400."""
    response = client.post("/render", json={"markdown": ""})

    assert response.status_code == 400


def test_render_returns_400_when_markdown_whitespace() -> None:
    """POST /render rejects whitespace-only Markdown with 400."""
    response = client.post("/render", json={"markdown": "   \n\t  "})

    assert response.status_code == 400


def test_render_returns_422_when_markdown_missing() -> None:
    """POST /render rejects a payload without markdown with 422."""
    response = client.post("/render", json={})

    assert response.status_code == 422


def test_render_returns_422_when_markdown_not_string() -> None:
    """POST /render rejects a non-string markdown value with 422."""
    response = client.post("/render", json={"markdown": 123})

    assert response.status_code == 422


def test_import_amail_md_skips_fastapi() -> None:
    """Importing amail_md must not pull the playground dependency."""
    script = "import sys, amail_md; print('fastapi' in sys.modules)"
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "False"


def test_import_playrun_app_loads_fastapi() -> None:
    """Importing playrun.app is what pulls fastapi into the process."""
    script = "import sys, playrun.app; print('fastapi' in sys.modules)"
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "True"


def test_cors_allows_configured_origin() -> None:
    """POST /render echoes access-control-allow-origin for an allowed origin."""
    response = cors_client.post(
        "/render",
        json={"markdown": "# Hi\n"},
        headers={"Origin": CORS_ORIGIN},
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == CORS_ORIGIN


def test_cors_preflight_allows_post_with_content_type() -> None:
    """OPTIONS preflight approves POST plus the JSON Content-Type header."""
    response = cors_client.options(
        "/render",
        headers={
            "Origin": CORS_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == CORS_ORIGIN
    assert "POST" in response.headers["access-control-allow-methods"]
    assert "content-type" in response.headers["access-control-allow-headers"].lower()


def test_cors_omits_header_for_disallowed_origin() -> None:
    """A request from an origin outside the allowlist gets no CORS header."""
    response = cors_client.post(
        "/render",
        json={"markdown": "# Hi\n"},
        headers={"Origin": "https://evil.example"},
    )

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers


def test_allowed_origins_from_env_returns_defaults_when_unset(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An unset environment variable falls back to the local Vite origins."""
    monkeypatch.delenv("PLAYRUN_ALLOWED_ORIGINS", raising=False)

    assert allowed_origins_from_env() == [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


def test_allowed_origins_from_env_returns_defaults_when_blank() -> None:
    """A blank value is treated as unset, not as an empty allowlist."""
    defaults = ["http://localhost:5173", "http://127.0.0.1:5173"]

    assert allowed_origins_from_env("") == defaults
    assert allowed_origins_from_env("   \n\t ") == defaults


def test_allowed_origins_from_env_splits_and_trims_comma_list() -> None:
    """A comma list is trimmed and empty entries are dropped."""
    value = " https://aros-team.github.io , ,https://preview.example "

    assert allowed_origins_from_env(value) == [
        "https://aros-team.github.io",
        "https://preview.example",
    ]


def test_allowed_origins_from_env_reads_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With no explicit value the helper reads PLAYRUN_ALLOWED_ORIGINS."""
    monkeypatch.setenv(
        "PLAYRUN_ALLOWED_ORIGINS", "https://one.example,https://two.example"
    )

    assert allowed_origins_from_env() == [
        "https://one.example",
        "https://two.example",
    ]
