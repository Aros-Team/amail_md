"""Tests for the PyPI packaging metadata and publication workflows."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
MAIN_PYPROJECT = ROOT / "pyproject.toml"
CRATE_DIR = ROOT / "crates" / "comrak_parser"
CRATE_PYPROJECT = CRATE_DIR / "pyproject.toml"
CRATE_CARGO = CRATE_DIR / "Cargo.toml"
WORKFLOWS = ROOT / ".github" / "workflows"


def _toml(path: Path) -> dict[str, Any]:
    """Load a TOML document as a plain mapping."""
    with path.open("rb") as handle:
        return tomllib.load(handle)


def _workflow(name: str) -> dict[str, Any]:
    """Load and parse a workflow YAML document."""
    data = yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def _triggers(workflow: dict[str, Any]) -> dict[str, Any]:
    """Return the trigger mapping, tolerating PyYAML's YAML 1.1 ``on`` key."""
    value = workflow.get("on", workflow.get(True))
    assert isinstance(value, dict)
    return value


def _publish_jobs(workflow: dict[str, Any]) -> list[dict[str, Any]]:
    """Return every job whose name starts with ``publish-``."""
    jobs = workflow["jobs"]
    assert isinstance(jobs, dict)
    return [
        job
        for name, job in jobs.items()
        if name.startswith("publish-") and isinstance(job, dict)
    ]


def test_main_metadata_is_ready_for_pypi() -> None:
    """The root package declares license, URLs and a bounded native dependency."""
    project = _toml(MAIN_PYPROJECT)["project"]

    assert project["license"] == "Apache-2.0"
    assert project["license-files"] == ["LICENSE"]
    assert project["requires-python"] == ">=3.13"
    assert "amail-md-comrak>=0.1.0,<0.2.0" in project["dependencies"]
    assert project["urls"]["Documentation"].endswith("/docs/")
    assert "Typing :: Typed" in project["classifiers"]


def test_sdist_vendors_the_native_crate() -> None:
    """The root sdist carries the crate so uv can build it from source."""
    backend = _toml(MAIN_PYPROJECT)["tool"]["uv"]["build-backend"]

    assert "crates/comrak_parser/**" in backend["source-include"]
    assert "crates/comrak_parser/target/**" in backend["source-exclude"]
    assert "crates/comrak_parser/.venv/**" in backend["source-exclude"]


def test_native_package_is_versioned_and_abi3_ready() -> None:
    """The crate ships one abi3 wheel compatible with Python 3.13 and newer."""
    pyproject = _toml(CRATE_PYPROJECT)
    cargo = _toml(CRATE_CARGO)

    assert pyproject["project"]["version"] == cargo["package"]["version"]
    assert pyproject["project"]["license"] == "Apache-2.0"
    assert pyproject["project"]["license-files"] == ["LICENSE"]
    assert (CRATE_DIR / "LICENSE").is_file()

    pyo3 = cargo["dependencies"]["pyo3"]
    assert "abi3-py313" in pyo3["features"]


def test_publish_workflows_use_trusted_publishing() -> None:
    """Both workflows publish with OIDC and environment-scoped jobs."""
    for name in ("publish.yml", "publish-comrak.yml"):
        workflow = _workflow(name)
        triggers = _triggers(workflow)
        assert "workflow_dispatch" in triggers

        jobs = _publish_jobs(workflow)
        assert {job.get("environment") for job in jobs} == {"pypi", "testpypi"}
        for job in jobs:
            assert job["permissions"]["id-token"] == "write"
            steps = job["steps"]
            assert any(
                str(step.get("uses", "")).startswith("pypa/gh-action-pypi-publish@")
                for step in steps
            )


def test_native_workflow_covers_the_pypi_platform_matrix() -> None:
    """The native build covers Linux manylinux, macOS universal2 and Windows."""
    workflow = _workflow("publish-comrak.yml")
    matrix = workflow["jobs"]["wheels"]["strategy"]["matrix"]["include"]
    targets = {entry["target"] for entry in matrix}
    assert {
        "x86_64-unknown-linux-gnu",
        "universal2-apple-darwin",
        "x86_64-pc-windows-msvc",
    } <= targets

    sdist_steps = workflow["jobs"]["sdist"]["steps"]
    assert any("maturin sdist" in step.get("run", "") for step in sdist_steps)


def test_main_workflow_validates_and_releases_the_tag() -> None:
    """The main build checks metadata and matches the release tag to the version."""
    workflow = _workflow("publish.yml")
    triggers = _triggers(workflow)
    assert "release" in triggers

    steps = workflow["jobs"]["build"]["steps"]
    runs = "\n".join(step.get("run", "") for step in steps)
    assert "uv build" in runs
    assert "twine check" in runs
    assert "GITHUB_REF_NAME" in runs
