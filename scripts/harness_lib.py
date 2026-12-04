# Copyright 2026 Aros Team
# Licensed under the Apache License, Version 2.0
"""
Pure decision logic for the two-stage harness.

No I/O, no subprocess, no framework imports. Testable with pytest.

Model:
  PLANNING    -> BACKLOG.md + docs/planning/** (no code, no tests)
  DEVELOPMENT -> story -> activities -> tasks

An activity belongs to exactly one story (``storyId``). Activities declare
their dependencies (``dependsOn``) and the paths they may write (``touches``).
The scheduler turns that into sequential batches of independent activities
that can run in parallel.
"""

from __future__ import annotations

import re
from typing import Any

STAGES = ["planning", "development"]
STATUSES = ["pending", "in_progress", "done", "blocked"]
STORY_STATUSES = ["pending", "active", "awaiting-approval", "done", "dropped"]
CLOSED_STATUSES = {"done", "blocked"}

STATE_PATHS = ["activities.json", "BACKLOG.md", "progress/", ".harness/"]

ACTIVITY_FIELDS = {"id", "storyId", "name", "status", "touches", "tasks"}
TASK_FIELDS = {"id", "description", "status"}


def parse_backlog(markdown: str | None) -> dict[str, Any]:
    """
    Parse BACKLOG.md user stories.

    A story only needs a heading and a status. Acceptance bullets and open
    questions are optional.
    """
    stories: list[dict[str, Any]] = []
    errors: list[str] = []
    lines = str(markdown or "").splitlines()
    in_fence = False
    current: dict[str, Any] | None = None
    section: str | None = None

    for raw in lines:
        if re.match(r"^\s*```", raw):
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        heading = re.match(r"^##\s+(US-\d+)\s+[—–:-]\s+(.+?)\s*$", raw)  # noqa: RUF001
        if heading:
            current = {
                "id": heading.group(1),
                "title": heading.group(2).strip(),
                "status": None,
                "value": "",
                "acceptance": [],
                "questions": [],
            }
            stories.append(current)
            section = None
            continue

        if current is None:
            continue
        if re.match(r"^##\s+", raw):
            current = None
            section = None
            continue

        bullet = re.match(r"^\s*[-*]\s+(.*)$", raw)
        if bullet:
            text = bullet.group(1).strip()
            status = re.match(r"^status:\s*(\S+)", text, re.IGNORECASE)
            if status:
                current["status"] = status.group(1).lower()
                section = None
                continue
            value = re.match(r"^value:\s*(.+)$", text, re.IGNORECASE)
            if value:
                current["value"] = value.group(1).strip()
                section = None
                continue
            if re.match(r"^acceptance:\s*$", text, re.IGNORECASE):
                section = "acceptance"
                continue
            if re.match(r"^open questions:\s*$", text, re.IGNORECASE):
                section = "questions"
                continue
            if section == "acceptance":
                current["acceptance"].append(text)
            elif section == "questions":
                current["questions"].append(text)
            continue

        if not raw.strip():
            section = None

    for story in stories:
        if not story["status"]:
            errors.append(f'{story["id"]}: missing "- status:" line')
        elif story["status"] not in STORY_STATUSES:
            errors.append(
                f'{story["id"]}: invalid status "{story["status"]}" '
                f"(expected {', '.join(STORY_STATUSES)})"
            )

    return {"stories": stories, "errors": errors}


def find_story(
    stories: list[dict[str, Any]] | None, story_id: str
) -> dict[str, Any] | None:
    """Return the story with the given id, or None."""
    for story in stories or []:
        if story.get("id") == story_id:
            return story
    return None


def active_story(stories: list[dict[str, Any]] | None) -> dict[str, Any] | None:
    """Return the single active story, or None if zero or more than one."""
    active = [s for s in (stories or []) if s.get("status") == "active"]
    return active[0] if len(active) == 1 else None


def awaiting_approval_story(
    stories: list[dict[str, Any]] | None,
) -> dict[str, Any] | None:
    """Return the first story awaiting approval, or None."""
    for story in stories or []:
        if story.get("status") == "awaiting-approval":
            return story
    return None


def normalize_activities(data: Any) -> list[dict[str, Any]]:  # noqa: ANN401
    """Normalize activities.json content to a list of activities."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and isinstance(data.get("activities"), list):
        return data["activities"]
    return []


def validate_activities(
    activities: list[dict[str, Any]] | None,
    stories: list[dict[str, Any]] | None,
) -> list[str]:
    """Return a list of human-readable errors. Empty means valid."""
    errors: list[str] = []
    story_ids = {s.get("id") for s in (stories or [])}
    ids: set[str] = set()

    for activity in activities or []:
        label = (activity or {}).get("id", "?")
        for field in sorted(ACTIVITY_FIELDS):
            if field not in (activity or {}):
                errors.append(f'activity {label}: missing required field "{field}"')
        aid = activity.get("id")
        if aid in ids:
            errors.append(f"activity {label}: duplicate id")
        if aid is not None:
            ids.add(aid)

        if activity.get("storyId") not in story_ids:
            errors.append(
                f'activity {label}: storyId "{activity.get("storyId")}" '
                "does not exist in BACKLOG.md"
            )
        if activity.get("status") not in STATUSES:
            errors.append(
                f'activity {label}: invalid status "{activity.get("status")}"'
            )

        tasks = activity.get("tasks")
        if not isinstance(tasks, list) or len(tasks) == 0:
            errors.append(f"activity {label}: needs at least one task")

        touches = activity.get("touches")
        if not isinstance(touches, list) or len(touches) == 0:
            errors.append(
                f'activity {label}: "touches" is required (paths this activity may write)'  # noqa: E501
            )

        depends = activity.get("dependsOn")
        if depends is not None and not isinstance(depends, list):
            errors.append(f'activity {label}: "dependsOn" must be an array')

        task_ids: set[str] = set()
        for task in tasks or []:
            for field in sorted(TASK_FIELDS):
                if field not in (task or {}):
                    errors.append(
                        f'task {label}/{(task or {}).get("id", "?")}: missing field "{field}"'  # noqa: E501
                    )
            tid = (task or {}).get("id")
            if tid in task_ids:
                errors.append(f"task {label}/{tid}: duplicate id")
            if tid is not None:
                task_ids.add(tid)
            if (task or {}).get("status") not in STATUSES:
                errors.append(
                    f'task {label}/{(task or {}).get("id")}: invalid status "{(task or {}).get("status")}"'  # noqa: E501
                )

    by_id = {a.get("id"): a for a in (activities or [])}
    for activity in activities or []:
        for dep in activity.get("dependsOn") or []:
            target = by_id.get(dep)
            if target is None:
                errors.append(
                    f'activity {activity.get("id")}: dependsOn "{dep}" does not exist'
                )
                continue
            if target.get("storyId") != activity.get("storyId"):
                errors.append(
                    f'activity {activity.get("id")}: dependsOn "{dep}" belongs to '
                    f'{target.get("storyId")}, not {activity.get("storyId")}'
                )
            if dep == activity.get("id"):
                errors.append(f'activity {activity.get("id")}: depends on itself')

    cycle = _find_cycle(activities or [])
    if cycle:
        errors.append(f"dependency cycle: {' -> '.join(cycle)}")

    return errors


def _find_cycle(activities: list[dict[str, Any]]) -> list[str] | None:
    """Return a cycle path if the dependency graph has one, else None."""
    by_id = {a.get("id"): a for a in activities}
    visiting: set[str] = set()
    visited: set[str] = set()
    stack: list[str] = []

    def dfs(node_id: str) -> list[str] | None:
        if node_id in visited:
            return None
        if node_id in visiting:
            if node_id in stack:
                idx = stack.index(node_id)
                return [*stack[idx:], node_id]
            return [node_id, node_id]
        visiting.add(node_id)
        stack.append(node_id)
        node = by_id.get(node_id)
        for dep in (node or {}).get("dependsOn") or []:
            if dep in by_id:
                found = dfs(dep)
                if found:
                    return found
        stack.pop()
        visiting.remove(node_id)
        visited.add(node_id)
        return None

    for activity in activities:
        aid = activity.get("id")
        if aid:
            found = dfs(aid)
            if found:
                return found
    return None


def story_activities(
    activities: list[dict[str, Any]] | None, story_id: str
) -> list[dict[str, Any]]:
    """Return activities belonging to a story."""
    return [a for a in (activities or []) if a.get("storyId") == story_id]


def story_is_complete(activities: list[dict[str, Any]] | None, story_id: str) -> bool:
    """Return True when the story has activities and all are done."""
    owned = story_activities(activities, story_id)
    return len(owned) > 0 and all(a.get("status") == "done" for a in owned)


def _normalize_prefix(value: str) -> str:
    prefix = str(value).replace("\\", "/").lstrip("./")
    prefix = re.sub(r"/+$", "", prefix)
    prefix = re.sub(r"/\*\*$", "", prefix)
    return re.sub(r"\*+$", "", prefix)


def touches_overlap(left: list[str] | None, right: list[str] | None) -> bool:
    """Return True when two touches lists share a path prefix."""
    for a in left or []:
        na = _normalize_prefix(a)
        for b in right or []:
            nb = _normalize_prefix(b)
            if not na or not nb:
                return True
            if na == nb or na.startswith(nb + "/") or nb.startswith(na + "/"):
                return True
    return False


def path_matches_touches(file_path: str, touches: list[str] | None) -> bool:
    """Return True when a file path is inside any touches prefix."""
    file_norm = str(file_path).replace("\\", "/").lstrip("./")
    for touch in touches or []:
        prefix = _normalize_prefix(touch)
        if not prefix:
            return True
        if file_norm == prefix or file_norm.startswith(prefix + "/"):
            return True
    return False


def plan_batches(
    activities: list[dict[str, Any]] | None, story_id: str
) -> list[dict[str, Any]]:
    """
    Compute sequential batches for a story.

    Ready = pending and every dependsOn is done/closed (done/blocked).
    A batch is a maximal conflict-free subset of ready activities (disjoint
    touches). Batches run sequentially; activities inside a batch run in
    parallel.
    """
    owned = [
        a
        for a in (activities or [])
        if a.get("storyId") == story_id and a.get("status") not in CLOSED_STATUSES
    ]
    by_id = {a.get("id"): a for a in (activities or []) if a.get("storyId") == story_id}
    done_ids = {
        a.get("id")
        for a in (activities or [])
        if a.get("storyId") == story_id and a.get("status") == "done"
    }
    remaining = {a["id"]: a for a in owned if a.get("id")}
    batches: list[dict[str, Any]] = []

    while remaining:
        ready = []
        for aid, activity in remaining.items():  # noqa: B007
            deps = activity.get("dependsOn") or []
            known_deps = [d for d in deps if d in by_id]
            if all(d in done_ids for d in known_deps):
                ready.append(activity)
        ready.sort(key=lambda a: str(a.get("id", "")))

        if not ready:
            blocked = []
            for aid, activity in remaining.items():
                deps = [
                    d
                    for d in (activity.get("dependsOn") or [])
                    if d in by_id and d not in done_ids
                ]
                blocked.append(
                    {"id": aid, "name": activity.get("name"), "waitingFor": deps}
                )
            blocked.sort(key=lambda x: str(x.get("id", "")))
            batches.append(
                {"index": len(batches) + 1, "activities": [], "blocked": blocked}
            )
            break

        batch: list[dict[str, Any]] = []
        for activity in ready:
            if any(
                touches_overlap(activity.get("touches"), b.get("touches"))
                for b in batch
            ):
                continue
            batch.append(activity)

        batch_ids = [a["id"] for a in batch]
        for aid in batch_ids:
            remaining.pop(aid, None)
            done_ids.add(aid)

        batches.append(
            {
                "index": len(batches) + 1,
                "activities": [
                    {
                        "id": a.get("id"),
                        "name": a.get("name"),
                        "touches": a.get("touches") or [],
                        "dependsOn": a.get("dependsOn") or [],
                    }
                    for a in batch
                ],
                "blocked": [],
            }
        )

    return batches


def claim_errors(
    activity: dict[str, Any] | None,
    activities: list[dict[str, Any]] | None,
    story_id: str,
) -> list[str]:
    """Return reasons why an activity cannot be claimed now. Empty = claimable."""
    errors: list[str] = []
    if activity is None:
        return ["activity not found"]

    if activity.get("storyId") != story_id:
        errors.append(
            f"activity {activity.get('id')} belongs to {activity.get('storyId')}, "
            f"not {story_id}"
        )
        return errors

    if activity.get("status") in CLOSED_STATUSES:
        errors.append(
            f"activity {activity.get('id')} is {activity.get('status')} "
            "and cannot be claimed"
        )

    batches = plan_batches(activities, story_id)
    current = next((b for b in batches if b.get("activities")), None)
    if current is None:
        errors.append(f"no runnable batch for {story_id}")
        return errors

    current_ids = {a.get("id") for a in current.get("activities", [])}
    if activity.get("id") not in current_ids:
        errors.append(
            f"activity {activity.get('id')} is not in the current batch; "
            f"current batch: {', '.join(sorted(current_ids))}"
        )
        return errors

    by_id = {a.get("id"): a for a in (activities or [])}
    unmet = []
    for dep in activity.get("dependsOn") or []:
        target = by_id.get(dep)
        if target is None or target.get("status") != "done":
            unmet.append(dep)
    if unmet:
        errors.append(
            f"activity {activity.get('id')} has unmet dependencies: {', '.join(unmet)}"
        )

    return errors


def mode_for_step(args: dict[str, Any], stage: str) -> str:
    """Resolve the harness mode from argv flags and stage."""
    if args.get("stage"):
        return "stage"
    if args.get("explain"):
        return "explain"
    if args.get("planning"):
        return "planning"
    if args.get("start_dev"):
        return "start-dev"
    if args.get("schedule") is not None:
        return "schedule"
    if args.get("claim"):
        return "claim"
    if args.get("activity"):
        return "activity"
    if args.get("story"):
        return "story"
    if args.get("approve_story"):
        return "approve-story"
    if args.get("fast"):
        return "fast"
    if args.get("changed"):
        return "changed"
    if stage == "planning":
        return "planning"
    return "default"


def describe_mode(mode: str) -> str:
    """Human description of a harness mode."""
    descriptions = {
        "stage": "stage/status report",
        "planning": "planning gates (foundation only; code and tests are locked)",
        "start-dev": (
            "one-way transition PLANNING -> DEVELOPMENT (requires --user-approved)"
        ),
        "schedule": "compute the next parallel batch for the active/selected story",
        "claim": "register an executor claim for the current batch",
        "activity": "activity gates (iteration + docsgen + touches scope)",
        "story": "story gates (full) + user approval check",
        "approve-story": "record user approval for a story",
        "fast": "changed-file format/lint + structure (no type/tests/build)",
        "changed": "iteration gates selected by the working tree",
        "default": (
            "iteration gates (changed format/lint + affected type + targeted tests)"
        ),
        "explain": "gate set (no commands run)",
    }
    return descriptions.get(mode, mode)
