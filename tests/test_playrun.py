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

from fastapi.testclient import TestClient

from playrun.app import app

client = TestClient(app)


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
    assert set(body) == {"html"}
    assert "<h1>Hello playrun</h1>" in body["html"]
    assert "<p>This is a test email.</p>" in body["html"]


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
