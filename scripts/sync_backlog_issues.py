#!/usr/bin/env python3
# Copyright 2026 Aros Team
# Licensed under the Apache License, Version 2.0
"""
Sync BACKLOG.md stories to GitHub issues.

Creates/updates issues for stories and closes them when stories are done/dropped.
Intended to run in GitHub Actions on push to main.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKLOG = ROOT / "BACKLOG.md"


def run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run a command and return the completed process."""
    return subprocess.run(cmd, text=True, capture_output=True, check=check)


def parse_backlog(text: str) -> list[dict[str, str]]:
    """Parse stories from BACKLOG.md."""
    stories: list[dict[str, str]] = []
    current: dict[str, str] | None = None
    for line in text.splitlines():
        m = re.match(r"^##\s+(US-\d+)\s+[—\u2013:-]\s+(.+?)\s*$", line)
        if m:
            current = {
                "id": m.group(1),
                "title": m.group(2).strip(),
                "status": "pending",
            }
            stories.append(current)
            continue
        if current:
            sm = re.match(r"^\s*-\s*status:\s*(\S+)", line, re.IGNORECASE)
            if sm:
                current["status"] = sm.group(1).lower()
    return stories


def gh_json(args: list[str]) -> object:
    """Run gh and parse JSON output."""
    res = run(["gh", *args], check=False)
    if res.returncode != 0:
        return None
    try:
        return json.loads(res.stdout)
    except Exception:
        return None


def find_issue(story_id: str) -> dict[str, object] | None:
    """Find an existing issue for a story by marker in body search."""
    res = run(
        [
            "gh",
            "issue",
            "list",
            "--state",
            "all",
            "--search",
            f'"[{story_id}]" in:title',
            "--json",
            "number,title,state",
            "--limit",
            "20",
        ],
        check=False,
    )
    if res.returncode != 0:
        return None
    try:
        items = json.loads(res.stdout)
    except Exception:
        return None
    for item in items:
        title = str(item.get("title", ""))
        if title.startswith(f"[{story_id}]"):
            return item
    return None


def issue_body(story: dict[str, str], backlog_text: str) -> str:
    """Build issue body from backlog section."""
    sid = story["id"]
    pattern = re.compile(
        rf"^##\s+{re.escape(sid)}\s+[—\u2013:-].*?(?=^##\s+US-|\Z)",
        re.MULTILINE | re.DOTALL,
    )
    m = pattern.search(backlog_text)
    section = m.group(0).strip() if m else f"## {sid}"
    return (
        f"Backlog story `{sid}` (synced from `BACKLOG.md`).\n\n"
        f"<!-- backlog-id: {sid} -->\n\n"
        f"{section}\n"
    )


def ensure_issue(story: dict[str, str], backlog_text: str, repo: str) -> None:
    """Create or update/close an issue for a story."""
    sid = story["id"]
    title = f"[{sid}] {story['title']}"
    desired_open = story["status"] not in {"done", "dropped"}
    existing = find_issue(sid)
    body = issue_body(story, backlog_text)

    if existing is None:
        if not desired_open:
            print(f"skip {sid} (done/dropped, no issue)")
            return
        res = run(
            [
                "gh",
                "issue",
                "create",
                "--repo",
                repo,
                "--title",
                title,
                "--body",
                body,
                "--label",
                "backlog",
            ],
            check=False,
        )
        if res.returncode != 0:
            res = run(
                [
                    "gh",
                    "issue",
                    "create",
                    "--repo",
                    repo,
                    "--title",
                    title,
                    "--body",
                    body,
                ],
                check=False,
            )
        if res.returncode == 0:
            print(f"created {sid}: {res.stdout.strip()}")
        else:
            print(f"error creating {sid}: {res.stderr.strip()}")
        return

    number = existing.get("number")
    state = str(existing.get("state", "")).lower()
    run(
        [
            "gh",
            "issue",
            "edit",
            str(number),
            "--repo",
            repo,
            "--title",
            title,
            "--body",
            body,
        ],
        check=False,
    )

    if desired_open and state == "closed":
        run(["gh", "issue", "reopen", str(number), "--repo", repo], check=False)
        print(f"reopened {sid} #{number}")
    elif not desired_open and state == "open":
        run(["gh", "issue", "close", str(number), "--repo", repo], check=False)
        print(f"closed {sid} #{number}")
    else:
        print(f"ok {sid} #{number} ({state})")


def main() -> None:
    """Sync backlog stories to GitHub issues."""
    repo = os.environ.get("GH_REPO") or os.environ.get("GITHUB_REPOSITORY")
    if not repo:
        res = run(
            ["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"],
            check=False,
        )
        repo = res.stdout.strip() if res.returncode == 0 else ""
    if not repo:
        raise SystemExit("GH_REPO/GITHUB_REPOSITORY not set and repo not detected")

    text = BACKLOG.read_text(encoding="utf-8")
    stories = parse_backlog(text)
    print(f"stories: {len(stories)} repo: {repo}")
    for story in stories:
        ensure_issue(story, text, repo)


if __name__ == "__main__":
    main()
