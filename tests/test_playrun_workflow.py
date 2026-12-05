"""Tests for the playrun container publishing workflow."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

WORKFLOW_PATH = (
    Path(__file__).resolve().parents[1] / ".github" / "workflows" / "playrun.yml"
)

# Paths whose changes must rebuild (and, outside PRs, republish) the image.
REQUIRED_PATHS = {
    "playrun/**",
    "src/**",
    "pyproject.toml",
    "uv.lock",
    ".github/workflows/playrun.yml",
}

NON_PR = "github.event_name != 'pull_request'"


@pytest.fixture(scope="module")
def workflow() -> dict[Any, Any]:
    """Load the parsed workflow document once per module."""
    data = yaml.safe_load(WORKFLOW_PATH.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


@pytest.fixture(scope="module")
def triggers(workflow: dict[Any, Any]) -> dict[Any, Any]:
    """Return the trigger mapping, tolerating PyYAML's YAML 1.1 ``on`` key."""
    # YAML 1.1 resolves the unquoted ``on`` key to boolean ``True``.
    value = workflow.get("on", workflow.get(True))
    assert isinstance(value, dict)
    return value


def _steps(workflow: dict[Any, Any]) -> list[dict[str, Any]]:
    """Flatten every step of every job, preserving order."""
    jobs = workflow["jobs"]
    assert isinstance(jobs, dict)
    steps: list[dict[str, Any]] = []
    for job in jobs.values():
        assert isinstance(job, dict)
        steps.extend(job.get("steps", []))
    return steps


def _step_with_uses(steps: list[dict[str, Any]], prefix: str) -> dict[str, Any]:
    """Return the single step whose ``uses`` starts with ``prefix``."""
    matches = [step for step in steps if str(step.get("uses", "")).startswith(prefix)]
    assert matches, f"no step uses {prefix}"
    return matches[0]


def test_triggers_cover_push_pr_and_manual_dispatch(
    triggers: dict[Any, Any],
) -> None:
    """The workflow runs on main pushes, pull requests and manual dispatch."""
    assert triggers["push"]["branches"] == ["main"]
    assert "pull_request" in triggers
    assert "workflow_dispatch" in triggers


@pytest.mark.parametrize("event", ["push", "pull_request"])
def test_path_filters_cover_build_inputs(triggers: dict[Any, Any], event: str) -> None:
    """Each event filters on every input the Docker build consumes."""
    paths = set(triggers[event]["paths"])
    assert paths >= REQUIRED_PATHS


def test_permissions_are_least_privilege_for_ghcr(
    workflow: dict[Any, Any],
) -> None:
    """The token reads contents and writes packages, nothing more."""
    assert workflow["permissions"] == {
        "contents": "read",
        "packages": "write",
    }


def test_build_push_step_targets_playrun_image(
    workflow: dict[Any, Any],
) -> None:
    """The build step uses the repo root context and the playrun Dockerfile."""
    build = _step_with_uses(_steps(workflow), "docker/build-push-action")
    with_ = build["with"]
    assert with_["context"] == "."
    assert with_["file"] == "playrun/Dockerfile"
    assert "linux/amd64" in with_["platforms"]


def test_build_push_step_publishes_latest_and_sha_tags(
    workflow: dict[Any, Any],
) -> None:
    """Each published image carries ``latest`` and the immutable commit SHA."""
    build = _step_with_uses(_steps(workflow), "docker/build-push-action")
    tags = [line.strip() for line in build["with"]["tags"].splitlines() if line.strip()]
    assert any(tag.endswith(":latest") for tag in tags)
    assert any(tag.endswith(":${{ github.sha }}") for tag in tags)


def test_pull_requests_build_without_pushing_or_logging_in(
    workflow: dict[Any, Any],
) -> None:
    """PRs only build: no registry login and an explicitly false push."""
    steps = _steps(workflow)
    build = _step_with_uses(steps, "docker/build-push-action")
    login = _step_with_uses(steps, "docker/login-action")
    assert build["with"]["push"] == "${{ github.event_name != 'pull_request' }}"
    assert login["if"] == NON_PR


def test_published_digest_is_written_to_the_job_summary(
    workflow: dict[Any, Any],
) -> None:
    """A post-push step appends the image digest to ``GITHUB_STEP_SUMMARY``."""
    steps = _steps(workflow)
    summaries = [step for step in steps if "GITHUB_STEP_SUMMARY" in step.get("run", "")]
    assert len(summaries) == 1
    summary = summaries[0]
    assert summary["if"] == NON_PR
    rendered = yaml.safe_dump(summary)
    assert "digest" in summary["run"].lower()
    # The value must be resolved dynamically, not typed into the summary.
    assert "${{" in rendered or "imagetools inspect" in summary["run"]


def test_build_disables_provenance_for_a_plain_manifest(
    workflow: dict[Any, Any],
) -> None:
    """Provenance is disabled so Cloud Run pulls a single-platform manifest."""
    build = _step_with_uses(_steps(workflow), "docker/build-push-action")
    assert build["with"]["provenance"] is False
