# Copyright 2026 Aros Team
# Licensed under the Apache License, Version 2.0
"""Tests for the pure harness decision logic."""

from __future__ import annotations

import sys
from pathlib import Path

# scripts/ is not a package; add it so we can import the pure lib.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from harness_lib import (
    claim_errors,
    describe_mode,
    find_story,
    mode_for_step,
    normalize_activities,
    parse_backlog,
    path_matches_touches,
    plan_batches,
    story_is_complete,
    touches_overlap,
    validate_activities,
)


def test_parse_backlog_extracts_stories_and_errors() -> None:
    """Parse stories and report missing/invalid status."""
    md = """
# Backlog

## US-001 — First
- status: pending
- value: v
- acceptance:
  - a
- open questions:
  - q

## US-002 — Second
- value: no status
"""
    result = parse_backlog(md)
    assert [s["id"] for s in result["stories"]] == ["US-001", "US-002"]
    assert result["stories"][0]["acceptance"] == ["a"]
    assert result["stories"][0]["questions"] == ["q"]
    assert any("US-002" in e and "missing" in e for e in result["errors"])


def test_parse_backlog_rejects_invalid_status() -> None:
    """Invalid story status is reported."""
    md = "## US-001 — X\n- status: flying\n"
    result = parse_backlog(md)
    assert any("invalid status" in e for e in result["errors"])


def test_find_story() -> None:
    """Find story by id."""
    stories = [{"id": "US-001"}, {"id": "US-002"}]
    assert find_story(stories, "US-002") == {"id": "US-002"}
    assert find_story(stories, "US-999") is None


def test_normalize_activities() -> None:
    """Accept list or {activities: [...]} shape."""
    acts = [{"id": "ACT-1"}]
    assert normalize_activities(acts) == acts
    assert normalize_activities({"activities": acts}) == acts
    assert normalize_activities({}) == []


def test_validate_activities_ok() -> None:
    """A valid activity produces no errors."""
    stories = [{"id": "US-001", "status": "active"}]
    activities = [
        {
            "id": "ACT-01",
            "storyId": "US-001",
            "name": "model",
            "status": "pending",
            "dependsOn": [],
            "touches": ["src/"],
            "tasks": [{"id": "T-01", "description": "doc", "status": "pending"}],
        }
    ]
    assert validate_activities(activities, stories) == []


def test_validate_activities_reports_problems() -> None:
    """Missing fields, bad refs, cycles and overlaps are reported."""
    stories = [{"id": "US-001", "status": "active"}]
    activities = [
        {
            "id": "ACT-01",
            "storyId": "US-999",
            "name": "a",
            "status": "pending",
            "dependsOn": ["ACT-02"],
            "touches": [],
            "tasks": [],
        },
        {
            "id": "ACT-02",
            "storyId": "US-001",
            "name": "b",
            "status": "bad",
            "dependsOn": ["ACT-01"],
            "touches": ["src/"],
            "tasks": [{"id": "T-01", "description": "x", "status": "pending"}],
        },
    ]
    errors = validate_activities(activities, stories)
    joined = "\n".join(errors)
    assert "storyId" in joined
    assert "touches" in joined
    assert "needs at least one task" in joined
    assert "invalid status" in joined
    assert "cycle" in joined


def test_plan_batches_respects_deps_and_touches() -> None:
    """Independent disjoint activities batch together; deps/touches serialize."""
    activities = [
        {
            "id": "ACT-01",
            "storyId": "US-1",
            "name": "a",
            "status": "pending",
            "dependsOn": [],
            "touches": ["src/a/"],
            "tasks": [{"id": "T1", "description": "d", "status": "pending"}],
        },
        {
            "id": "ACT-02",
            "storyId": "US-1",
            "name": "b",
            "status": "pending",
            "dependsOn": [],
            "touches": ["src/b/"],
            "tasks": [{"id": "T1", "description": "d", "status": "pending"}],
        },
        {
            "id": "ACT-03",
            "storyId": "US-1",
            "name": "c",
            "status": "pending",
            "dependsOn": ["ACT-01"],
            "touches": ["src/a/"],
            "tasks": [{"id": "T1", "description": "d", "status": "pending"}],
        },
        {
            "id": "ACT-04",
            "storyId": "US-1",
            "name": "d",
            "status": "pending",
            "dependsOn": [],
            "touches": ["src/a/util/"],
            "tasks": [{"id": "T1", "description": "d", "status": "pending"}],
        },
    ]
    batches = plan_batches(activities, "US-1")
    # ACT-01 and ACT-02 disjoint -> same batch
    ids0 = {a["id"] for a in batches[0]["activities"]}
    assert ids0 == {"ACT-01", "ACT-02"}
    # ACT-03 depends on ACT-01 so it must come after batch 1
    all_ids = [a["id"] for b in batches for a in b["activities"]]
    assert all_ids.index("ACT-03") > all_ids.index("ACT-01")
    # ACT-04 overlaps ACT-01 touches (src/a/ vs src/a/util/) so it cannot be in batch 1
    assert "ACT-04" not in ids0
    # All four are scheduled
    assert set(all_ids) == {"ACT-01", "ACT-02", "ACT-03", "ACT-04"}


def test_touches_overlap_and_path_match() -> None:
    """Touch overlap and path matching behave as prefixes."""
    assert touches_overlap(["src/a/"], ["src/a/util/"]) is True
    assert touches_overlap(["src/a/"], ["src/b/"]) is False
    assert path_matches_touches("src/a/foo.py", ["src/a/"]) is True
    assert path_matches_touches("src/ab/foo.py", ["src/a/"]) is False
    assert path_matches_touches("docs/x.md", ["src/a/"]) is False


def test_claim_errors() -> None:
    """Claim rejects out-of-batch or unmet deps."""
    activities = [
        {
            "id": "ACT-01",
            "storyId": "US-1",
            "name": "a",
            "status": "pending",
            "dependsOn": [],
            "touches": ["src/a/"],
            "tasks": [{"id": "T1", "description": "d", "status": "pending"}],
        },
        {
            "id": "ACT-02",
            "storyId": "US-1",
            "name": "b",
            "status": "pending",
            "dependsOn": ["ACT-01"],
            "touches": ["src/b/"],
            "tasks": [{"id": "T1", "description": "d", "status": "pending"}],
        },
    ]
    assert claim_errors(activities[0], activities, "US-1") == []
    errs = claim_errors(activities[1], activities, "US-1")
    assert any("current batch" in e for e in errs)
    # wrong story
    errs2 = claim_errors(activities[0], activities, "US-9")
    assert any("belongs to" in e for e in errs2)


def test_story_is_complete() -> None:
    """Story is complete only when it has activities and all are done."""
    activities = [
        {"id": "ACT-01", "storyId": "US-1", "status": "done"},
        {"id": "ACT-02", "storyId": "US-1", "status": "done"},
    ]
    assert story_is_complete(activities, "US-1") is True
    activities[1]["status"] = "pending"
    assert story_is_complete(activities, "US-1") is False
    assert story_is_complete([], "US-1") is False


def test_mode_for_step() -> None:
    """Mode resolution respects flags and stage."""
    assert mode_for_step({"fast": True}, "development") == "fast"
    assert mode_for_step({"planning": True}, "development") == "planning"
    assert mode_for_step({}, "planning") == "planning"
    assert mode_for_step({}, "development") == "default"
    assert mode_for_step({"story": "US-1"}, "development") == "story"
    assert describe_mode("planning")
