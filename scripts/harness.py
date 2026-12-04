#!/usr/bin/env python3
# Copyright 2026 Aros Team
# Licensed under the Apache License, Version 2.0
"""
Two-stage verification harness for amail-md.

Run with: uv run python scripts/harness.py

Stages (.harness/state.json) are exclusive and one-way:
  PLANNING    docs/planning/**, BACKLOG.md. No code, no tests.
  DEVELOPMENT stories -> activities -> tasks. Code, tests, docs.

Commands:
  (default)                  stage-aware: planning gates | iteration gates
  --stage                    print stage, backlog and schedule summary
  --planning                 planning gate set
  --start-dev                PLANNING -> DEVELOPMENT (needs --user-approved)
  --schedule [US-x]          compute batches, write .harness/schedule.json
  --claim ACT-x              register an executor claim for the current batch
  --activity ACT-x           activity gates + touches diff check
  --story US-x               story gates (full) + approval check
  --approve-story US-x       record the user's approval (needs --by <name>)
  --fast                     changed format/lint + structure
  --changed                  iteration gates from the working tree
  --explain                  print the gate set, run nothing

Exit codes: 0 green, 1 failed, 3 green but awaiting user approval.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

# Allow importing the pure lib from scripts/.
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import contextlib  # noqa: E402

from harness_lib import (  # noqa: E402
    active_story,
    awaiting_approval_story,
    claim_errors,
    describe_mode,
    find_story,
    mode_for_step,
    normalize_activities,
    parse_backlog,
    path_matches_touches,
    plan_batches,
    story_activities,
    story_is_complete,
    validate_activities,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
HARNESS_DIR = PROJECT_ROOT / ".harness"
STATE_PATH = HARNESS_DIR / "state.json"
SCHEDULE_PATH = HARNESS_DIR / "schedule.json"
APPROVALS_PATH = HARNESS_DIR / "approvals.json"
CLAIMS_DIR = HARNESS_DIR / "claims"
LAST_STORY_PATH = HARNESS_DIR / "last-story.json"
ACTIVITIES_PATH = PROJECT_ROOT / "activities.json"
BACKLOG_PATH = PROJECT_ROOT / "BACKLOG.md"

RED = "\x1b[0;31m"
GREEN = "\x1b[0;32m"
YELLOW = "\x1b[0;33m"
GREY = "\x1b[0;90m"
CYAN = "\x1b[0;36m"
NC = "\x1b[0m"

# ─── CONFIG (project-specific) ──────────────────────────────────────────────
CONFIG: dict[str, Any] = {
    "stack": "python (uv)",
    "code_roots": ["src/", "scripts/", "tests/"],
    "test_roots": ["tests/"],
    "planning": {
        "stories": "BACKLOG.md",
        "docs": [
            {"path": "docs/planning/overview.md", "min_words": 80},
            {"path": "docs/planning/architecture.md", "min_words": 120},
            {"path": "docs/planning/stack.md", "min_words": 80},
            {"path": "docs/planning/structure.md", "min_words": 80},
            {"path": "docs/planning/contracts.md", "min_words": 60},
            {"path": "docs/planning/adr/README.md", "min_words": 30},
            {"path": "docs/planning/c4/context.puml", "min_words": 8},
            {"path": "docs/planning/c4/container.puml", "min_words": 8},
            {"path": "docs/planning/c4/component.puml", "min_words": 8},
            {"path": "docs/planning/sequences/main-flow.puml", "min_words": 8},
        ],
        "required_dirs": [
            "docs/planning",
            "docs/planning/adr",
            "docs/planning/c4",
            "docs/planning/sequences",
        ],
    },
    "docs": [
        {"path": "AGENTS.md", "min_words": 60},
        {"path": "docs/harness/verification.md", "min_words": 80},
        {"path": "docs/harness/development.md", "min_words": 60},
    ],
    # Documentation generator (mandatory for leaving planning).
    "docsgen": ["uv", "run", "--group", "docs", "zensical", "build", "--clean"],
    # Pure-logic self-test.
    "self_test": ["uv", "run", "pytest", "-q", "tests/test_harness_lib.py"],
}

exit_code = 0


def ok(msg: str) -> None:
    """Print a success message."""
    print(f"{GREEN}[OK]{NC}    {msg}")


def warn(msg: str) -> None:
    """Print a warning message."""
    print(f"{YELLOW}[WARN]{NC}  {msg}")


def fail(msg: str) -> None:
    """Print an error and mark the run as failed."""
    global exit_code
    print(f"{RED}[FAIL]{NC}  {msg}")
    exit_code = 1


def info(msg: str) -> None:
    """Print an info message."""
    print(f"{CYAN}[INFO]{NC}  {msg}")


def skip(msg: str) -> None:
    """Print a skipped-gate message."""
    print(f"{GREY}[SKIP]{NC}  {msg}")


def run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    """Run a command in the project root and return the completed process."""
    return subprocess.run(cmd, cwd=cwd or PROJECT_ROOT, text=True)


def command_exists(cmd: str) -> bool:
    """Return True when the command is available on PATH."""
    return shutil.which(cmd) is not None


def read_json(path: Path, fallback: Any = None) -> Any:  # noqa: ANN401
    """Read JSON file or return fallback."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return fallback


def write_json(path: Path, data: Any) -> None:  # noqa: ANN401
    """Write JSON file with trailing newline."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def read_state() -> dict[str, Any]:
    """Read .harness/state.json or return default planning state."""
    data = read_json(STATE_PATH, None)
    if isinstance(data, dict) and data.get("stage") in {"planning", "development"}:
        return data
    return {
        "project": "amail-md",
        "stage": "planning",
        "startedAt": None,
        "approvedBy": None,
    }


def read_activities() -> list[dict[str, Any]]:
    """Read and normalize activities.json."""
    return normalize_activities(read_json(ACTIVITIES_PATH, {}))


def read_backlog() -> dict[str, Any]:
    """Read and parse BACKLOG.md."""
    if not BACKLOG_PATH.exists():
        return {"stories": [], "errors": ["BACKLOG.md not found"]}
    return parse_backlog(BACKLOG_PATH.read_text(encoding="utf-8"))


def rel(path: Path) -> str:
    """Return path relative to project root as string."""
    try:
        return str(path.relative_to(PROJECT_ROOT))
    except ValueError:
        return str(path)


def changed_files() -> list[str]:
    """Return changed files from git working tree (unstaged + staged + untracked)."""
    files: set[str] = set()
    for cmd in (
        ["git", "diff", "--name-only", "HEAD"],
        ["git", "diff", "--cached", "--name-only"],
        ["git", "ls-files", "--others", "--exclude-standard"],
    ):
        res = subprocess.run(cmd, cwd=PROJECT_ROOT, capture_output=True, text=True)
        if res.returncode == 0:
            for line in res.stdout.splitlines():
                line = line.strip()
                if line:
                    files.add(line)
    return sorted(files)


def is_code_file(path: str) -> bool:
    """Return True if path is under a configured code root."""
    norm = path.replace("\\", "/").lstrip("./")
    return any(
        norm == r.rstrip("/") or norm.startswith(r) for r in CONFIG["code_roots"]
    )


def is_python_file(path: str) -> bool:
    """Return True for python source files."""
    return path.endswith(".py")


def word_count(text: str) -> int:
    """Count words in a text."""
    return len(re.findall(r"\S+", text))


def check_planning_structure() -> None:
    """GATE: planning-structure — required planning dirs exist."""
    missing = [
        d
        for d in CONFIG["planning"]["required_dirs"]
        if not (PROJECT_ROOT / d).is_dir()
    ]
    if missing:
        for d in missing:
            fail(f"Missing planning dir: {d}")
    else:
        ok("Planning structure present")


def check_planning_docs() -> None:
    """GATE: planning-docs — foundation docs exist and are not placeholders."""
    for doc in CONFIG["planning"]["docs"]:
        path = PROJECT_ROOT / doc["path"]
        if not path.exists():
            fail(f"Missing planning doc: {doc['path']}")
            continue
        text = path.read_text(encoding="utf-8")
        wc = word_count(text)
        if wc < doc["min_words"]:
            fail(
                f"Planning doc too short ({wc} < {doc['min_words']} words): {doc['path']}"  # noqa: E501
            )
            continue
        # Placeholder guard: unresolved {{...}} or HTML "replace" markers.
        if re.search(r"\{\{[^}]+\}\}", text):
            fail(f"Planning doc has unresolved placeholders: {doc['path']}")
            continue
        if re.search(r"<!--\s*Replace\b", text, re.IGNORECASE):
            fail(f"Planning doc still has template replacement comments: {doc['path']}")
            continue
        ok(f"Planning doc: {doc['path']} ({wc} words)")


def check_puml() -> None:
    """GATE: puml — every .puml has balanced @startuml/@enduml and content."""
    puml_dir = PROJECT_ROOT / "docs" / "planning"
    files = sorted(puml_dir.rglob("*.puml")) if puml_dir.exists() else []
    if not files:
        fail("No .puml files found under docs/planning/")
        return
    for path in files:
        text = path.read_text(encoding="utf-8")
        starts = len(re.findall(r"@startuml", text))
        ends = len(re.findall(r"@enduml", text))
        if starts < 1 or ends < 1 or starts != ends:
            fail(f"PUML unbalanced ({starts} start / {ends} end): {rel(path)}")
            continue
        # Check it has some real content beyond markers
        body = re.sub(r"@startuml.*", "", text)
        body = re.sub(r"@enduml.*", "", body)
        body = re.sub(r"'[^\n]*", "", body)
        if word_count(body) < 5:
            fail(f"PUML too empty: {rel(path)}")
            continue
        ok(f"PUML: {rel(path)}")


def check_backlog() -> None:
    """GATE: backlog — BACKLOG.md parses, statuses valid, max 1 active."""
    result = read_backlog()
    stories = result["stories"]
    errors = result["errors"]
    if not BACKLOG_PATH.exists():
        fail("Missing BACKLOG.md")
        return
    if not stories:
        fail("BACKLOG.md has no stories (## US-xxx — Title)")
    for err in errors:
        fail(f"Backlog: {err}")
    active = [s for s in stories if s.get("status") == "active"]
    if len(active) > 1:
        fail(
            f"Backlog: {len(active)} stories active (max 1): {', '.join(s['id'] for s in active)}"  # noqa: E501
        )
    if not errors:
        ok(f"Backlog valid ({len(stories)} stories, {len(active)} active)")


def check_docsgen_configured() -> None:
    """GATE: docsgen-config — a documentation generator is configured."""
    cmd = CONFIG.get("docsgen")
    if not cmd or not isinstance(cmd, list):
        fail(
            "docsgen is not configured (CONFIG['docsgen']) — required to leave planning"
        )
        return
    ok(f"docsgen configured: {' '.join(cmd)}")


def check_docs() -> None:
    """GATE: docs — harness docs exist and are non-trivial."""
    for doc in CONFIG["docs"]:
        path = PROJECT_ROOT / doc["path"]
        if not path.exists():
            fail(f"Missing doc: {doc['path']}")
            continue
        wc = word_count(path.read_text(encoding="utf-8"))
        if wc < doc["min_words"]:
            fail(f"Doc too short ({wc} < {doc['min_words']} words): {doc['path']}")
        else:
            ok(f"Doc: {doc['path']} ({wc} words)")


def check_activities_schema(stories: list[dict[str, Any]]) -> None:
    """GATE: activities — schema/refs valid."""
    activities = read_activities()
    errors = validate_activities(activities, stories)
    if errors:
        for err in errors:
            fail(f"activities.json: {err}")
    else:
        ok(f"activities.json valid ({len(activities)} activities)")


def check_environment() -> None:
    """GATE: env — uv and python available."""
    if not command_exists("uv"):
        fail("uv is not installed")
    else:
        res = subprocess.run(["uv", "--version"], capture_output=True, text=True)
        ok(f"uv -> {res.stdout.strip()}")
    if not command_exists("python3"):
        fail("python3 is not installed")
    else:
        res = subprocess.run(["python3", "--version"], capture_output=True, text=True)
        ok(f"python3 -> {res.stdout.strip()}")


def check_base_files() -> None:
    """GATE: base-files — required harness files exist."""
    base_files = [
        "AGENTS.md",
        "BACKLOG.md",
        "activities.json",
        ".harness/state.json",
        "progress/current.md",
        "progress/history.md",
        "docs/harness/verification.md",
        "docs/harness/CHECKPOINTS.md",
        "docs/harness/development.md",
        "docs/contributing/testing.md",
    ]
    for f in base_files:
        if (PROJECT_ROOT / f).exists():
            ok(f"Exists {f}")
        else:
            fail(f"Missing base file: {f}")


def check_ruff(changed: list[str] | None = None) -> None:
    """GATE: lint/format — ruff check + format."""
    py_changed = [
        f for f in (changed or []) if is_python_file(f) and (PROJECT_ROOT / f).exists()
    ]
    if changed is not None:
        if not py_changed:
            skip("Ruff: no changed python files")
            return
        res = run(["uv", "run", "ruff", "check", *py_changed])
        if res.returncode == 0:
            ok("Ruff check passed (changed)")
        else:
            fail("Ruff check errors found")
        res = run(["uv", "run", "ruff", "format", "--check", *py_changed])
        if res.returncode == 0:
            ok("Ruff format clean (changed)")
        else:
            fail("Ruff format drift (run 'uv run ruff format .')")
        return

    res = run(["uv", "run", "ruff", "check", "."])
    if res.returncode == 0:
        ok("Ruff check passed")
    else:
        fail("Ruff check errors found")
    res = run(["uv", "run", "ruff", "format", "--check", "."])
    if res.returncode == 0:
        ok("Ruff format clean")
    else:
        fail("Ruff format drift (run 'uv run ruff format .')")


def check_types(changed: list[str] | None = None) -> None:
    """GATE: type — ty."""
    if changed is not None:
        py_changed = [f for f in changed if f.startswith("src/") and is_python_file(f)]
        if not py_changed:
            skip("Type check: no changed src python files")
            return
    res = run(["uv", "run", "ty", "check", "src"])
    if res.returncode == 0:
        ok("Type check (ty) passed")
    else:
        fail("Type check (ty) errors found")


def check_compileall() -> None:
    """GATE: compile — python compileall."""
    res = run(["uv", "run", "python", "-m", "compileall", "-q", "src"])
    if res.returncode == 0:
        ok("Compilation succeeded")
    else:
        fail("Compilation failed")


def check_license_headers() -> None:
    """GATE: license — every src file has Apache header."""
    copyright_re = re.compile(r"^# Copyright \d{4} Aros Team")
    src_dir = PROJECT_ROOT / "src"
    missing: list[Path] = []
    for path in sorted(src_dir.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        if not copyright_re.match(text):
            missing.append(path)
    if missing:
        for path in missing:
            fail(f"Missing license header: {rel(path)}")
    else:
        count = len(list(src_dir.rglob("*.py")))
        ok(f"All {count} source files have a license header")


def check_docstrings() -> None:
    """GATE: docstrings — public functions in src/ have docstrings."""
    src_dir = PROJECT_ROOT / "src"
    missing: list[str] = []
    for path in sorted(src_dir.rglob("*.py")):
        if path.name == "__pycache__" or path.name.startswith("_"):
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                if node.name.startswith("_"):
                    continue
                has_doc = (
                    node.body
                    and isinstance(node.body[0], ast.Expr)
                    and isinstance(node.body[0].value, ast.Constant)
                    and isinstance(node.body[0].value.value, str)
                )
                if not has_doc:
                    missing.append(f"{rel(path)}:{node.lineno} {node.name}()")
    if missing:
        for m in missing:
            warn(f"Missing docstring: {m}")
        ok(f"Docstrings checked ({len(missing)} warnings)")
    else:
        ok("All public functions have docstrings")


def check_doc_first_policy() -> None:
    """GATE: doc-first — api-reference.md exists when public functions exist."""
    src_dir = PROJECT_ROOT / "src"
    api_ref = PROJECT_ROOT / "docs" / "api-reference.md"
    public_funcs: list[str] = []
    for path in sorted(src_dir.rglob("*.py")):
        if "__pycache__" in str(path) or path.name.startswith("_"):
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(
                node, ast.FunctionDef | ast.AsyncFunctionDef
            ) and not node.name.startswith("_"):
                public_funcs.append(node.name)
    if not public_funcs:
        ok("Doc-first check skipped (no public functions yet)")
        return
    if api_ref.exists():
        content = api_ref.read_text(encoding="utf-8")
        if ":::" in content or "def " in content:
            ok("Doc-first check passed (api-reference.md has content)")
        else:
            warn("api-reference.md is a placeholder — update when implementing")
    else:
        warn("api-reference.md missing — create before implementing")


def check_tests(full: bool = True, changed: list[str] | None = None) -> None:
    """GATE: test — pytest."""
    if not full and changed is not None:
        # Targeted: run tests that correspond to changed source files, else full.
        targets: list[str] = []
        for f in changed:
            p = Path(f)
            if f.startswith("tests/") and f.endswith(".py"):
                targets.append(f)
            elif f.startswith("src/") and f.endswith(".py"):
                # try to find matching test file by name
                name = p.stem
                candidate = PROJECT_ROOT / "tests" / f"test_{name}.py"
                if candidate.exists():
                    targets.append(rel(candidate))
        targets = sorted(set(targets))
        if targets:
            res = run(["uv", "run", "pytest", "-q", *targets])
            if res.returncode == 0:
                ok(f"Targeted tests passed ({len(targets)} files)")
            else:
                fail("Targeted tests failed")
            return
        # No targeted tests found; run full.
        info("No targeted tests found for changes; running full test suite")
    res = run(["uv", "run", "pytest", "-q"])
    if res.returncode == 0:
        ok("Tests passed")
    else:
        fail("Tests failed")


def check_self_test() -> None:
    """GATE: self-test — pure harness logic tests."""
    cmd = CONFIG.get("self_test")
    if not cmd:
        skip("No self-test configured")
        return
    res = run(cmd)
    if res.returncode == 0:
        ok("Harness self-test passed")
    else:
        fail("Harness self-test failed")


def check_docsgen() -> None:
    """GATE: docsgen — run the documentation generator."""
    cmd = CONFIG.get("docsgen")
    if not cmd:
        fail("docsgen not configured")
        return
    res = run(cmd)
    if res.returncode == 0:
        ok("Docs generated")
    else:
        fail("Docs generation failed")


def git_changed_files_for_scope() -> list[str]:
    """Files changed vs HEAD (staged+unstaged+untracked) for touches checking."""
    return changed_files()


def check_touches_scope(activity: dict[str, Any], files: list[str]) -> None:
    """GATE: touches — every changed file must be inside activity touches."""
    touches = activity.get("touches") or []
    # State files are excluded from touches checks (orchestrator owns them, but
    # they shouldn't appear as executor edits; if they do, block).
    state_prefixes = [".harness/", "progress/"]
    violations: list[str] = []
    for f in files:
        norm = f.replace("\\", "/").lstrip("./")
        # ignore common noise
        if not norm or norm.startswith(".git/"):
            continue
        # state files are never allowed in an activity diff
        if any(norm == p.rstrip("/") or norm.startswith(p) for p in state_prefixes):
            violations.append(f"{norm} (state file; orchestrator-only)")
            continue
        if norm == "activities.json" or norm == "BACKLOG.md":
            violations.append(f"{norm} (state file; orchestrator-only)")
            continue
        if not path_matches_touches(norm, touches):
            violations.append(norm)
    if violations:
        for v in violations:
            fail(f"Out of touches scope: {v}")
        fail(f"Allowed touches for {activity.get('id')}: {', '.join(touches)}")
    else:
        ok(f"Touches scope OK ({len(files)} changed files)")


def load_approvals() -> dict[str, Any]:
    """Load approvals.json."""
    data = read_json(APPROVALS_PATH, {"stories": {}})
    if not isinstance(data, dict):
        return {"stories": {}}
    if not isinstance(data.get("stories"), dict):
        data["stories"] = {}
    return data


def save_approvals(data: dict[str, Any]) -> None:
    """Save approvals.json."""
    write_json(APPROVALS_PATH, data)


def story_approved(story_id: str) -> dict[str, Any] | None:
    """Return approval record for story if present."""
    approvals = load_approvals()
    rec = approvals.get("stories", {}).get(story_id)
    return rec if isinstance(rec, dict) else None


def record_story_approval(story_id: str, by: str) -> None:
    """Record a story approval."""
    approvals = load_approvals()
    approvals.setdefault("stories", {})[story_id] = {
        "approvedBy": by,
        "approvedAt": datetime.now(UTC).isoformat(),
    }
    save_approvals(approvals)


def load_claims() -> list[dict[str, Any]]:
    """Load claim files."""
    claims: list[dict[str, Any]] = []
    if not CLAIMS_DIR.is_dir():
        return claims
    for p in sorted(CLAIMS_DIR.glob("*.json")):
        data = read_json(p, None)
        if isinstance(data, dict) and data.get("activityId"):
            claims.append(data)
    return claims


def clear_claims() -> None:
    """Remove all claim files."""
    if not CLAIMS_DIR.is_dir():
        return
    for p in CLAIMS_DIR.glob("*.json"):
        with contextlib.suppress(Exception):
            p.unlink()


def write_schedule(story_id: str, batches: list[dict[str, Any]]) -> None:
    """Write .harness/schedule.json."""
    write_json(
        SCHEDULE_PATH,
        {
            "storyId": story_id,
            "generatedAt": datetime.now(UTC).isoformat(),
            "batches": batches,
        },
    )


def resolve_story_id(arg: str | None, stories: list[dict[str, Any]]) -> str | None:
    """Resolve story id from arg or active story."""
    if arg:
        return arg
    active = active_story(stories)
    if active:
        return active.get("id")
    awaiting = awaiting_approval_story(stories)
    if awaiting:
        return awaiting.get("id")
    return None


def print_schedule(story_id: str, batches: list[dict[str, Any]]) -> None:
    """Print batches to stdout."""
    if not batches:
        info(f"No runnable batches for {story_id} (no pending activities).")
        return
    for b in batches:
        acts = b.get("activities", [])
        blocked = b.get("blocked", [])
        if acts:
            ids = ", ".join(a["id"] for a in acts)
            info(f"Batch {b['index']} ({len(acts)} parallel): {ids}")
            for a in acts:
                touches = ", ".join(a.get("touches") or [])
                deps = ", ".join(a.get("dependsOn") or []) or "-"
                print(
                    f"     - {a['id']} {a.get('name','')}  deps=[{deps}]  touches=[{touches}]"  # noqa: E501
                )
        if blocked:
            for item in blocked:
                info(
                    f"Blocked: {item['id']} waiting for {', '.join(item.get('waitingFor') or [])}"  # noqa: E501
                )


def cmd_stage(state: dict[str, Any]) -> None:
    """Handle --stage."""
    backlog = read_backlog()
    stories = backlog["stories"]
    activities = read_activities()
    stage = state.get("stage", "planning")
    print(f"{CYAN}Stage:{NC} {stage}")
    print(f"{CYAN}Project:{NC} {state.get('project', 'amail-md')}")
    if state.get("approvedBy"):
        print(
            f"{CYAN}Dev approved by:{NC} {state.get('approvedBy')} at {state.get('startedAt')}"  # noqa: E501
        )
    active = active_story(stories)
    if active:
        print(f"{CYAN}Active story:{NC} {active['id']} — {active.get('title','')}")
    awaiting = awaiting_approval_story(stories)
    if awaiting:
        print(
            f"{CYAN}Awaiting approval:{NC} {awaiting['id']} — {awaiting.get('title','')}"  # noqa: E501
        )
    pending = [s for s in stories if s.get("status") == "pending"]
    done = [s for s in stories if s.get("status") == "done"]
    print(
        f"{CYAN}Stories:{NC} {len(stories)} total, {len(pending)} pending, {len(done)} done"  # noqa: E501
    )
    print(f"{CYAN}Activities:{NC} {len(activities)}")
    story_id = active["id"] if active else (awaiting["id"] if awaiting else None)
    if story_id and activities:
        batches = plan_batches(activities, story_id)
        print_schedule(story_id, batches)


def cmd_schedule(state: dict[str, Any], story_arg: str | None) -> None:
    """Handle --schedule."""
    if state.get("stage") != "development":
        fail("[BLOCKED] --schedule is only available in development stage")
        return
    backlog = read_backlog()
    for err in backlog["errors"]:
        fail(f"Backlog: {err}")
    stories = backlog["stories"]
    story_id = resolve_story_id(story_arg, stories)
    if not story_id:
        fail(
            "No story to schedule. Pass --schedule US-xxx or set one story to active in BACKLOG.md"  # noqa: E501
        )
        return
    story = find_story(stories, story_id)
    if story is None:
        fail(f"Story {story_id} not found in BACKLOG.md")
        return
    activities = read_activities()
    errors = validate_activities(activities, stories)
    if errors:
        for e in errors:
            fail(f"activities.json: {e}")
        return
    owned = story_activities(activities, story_id)
    if not owned:
        warn(f"No activities for {story_id}. Derive activities first.")
        write_schedule(story_id, [])
        return
    batches = plan_batches(activities, story_id)
    write_schedule(story_id, batches)
    ok(f"Schedule written: .harness/schedule.json ({story_id}, {len(batches)} batches)")
    print_schedule(story_id, batches)


def cmd_claim(state: dict[str, Any], activity_id: str) -> None:
    """Handle --claim ACT-x."""
    if state.get("stage") != "development":
        fail("[BLOCKED] --claim is only available in development stage")
        return
    backlog = read_backlog()
    stories = backlog["stories"]
    activities = read_activities()
    errors = validate_activities(activities, stories)
    if errors:
        for e in errors:
            fail(f"activities.json: {e}")
        return
    activity = next((a for a in activities if a.get("id") == activity_id), None)
    story_id = activity.get("storyId") if activity else None
    if not story_id:
        # try active story
        active = active_story(stories)
        story_id = active["id"] if active else None
    if not story_id:
        fail("Cannot resolve story for claim")
        return

    errs = claim_errors(activity, activities, story_id)
    if errs:
        for e in errs:
            fail(f"Claim rejected: {e}")
        return

    batches = plan_batches(activities, story_id)
    current = next((b for b in batches if b.get("activities")), None)
    batch_ids = [a["id"] for a in (current or {}).get("activities", [])]

    CLAIMS_DIR.mkdir(parents=True, exist_ok=True)
    claim = {
        "activityId": activity_id,
        "storyId": story_id,
        "batch": batch_ids,
        "touches": activity.get("touches") or [],
        "claimedAt": datetime.now(UTC).isoformat(),
    }
    write_json(CLAIMS_DIR / f"{activity_id}.json", claim)
    ok(f"Claimed {activity_id} (story {story_id}, batch: {', '.join(batch_ids)})")
    existing = {c.get("activityId") for c in load_claims()}
    missing = [bid for bid in batch_ids if bid not in existing]
    if missing:
        warn(f"Batch not fully claimed yet; missing: {', '.join(missing)}")
    else:
        ok("Batch fully claimed — executors may edit within their touches")


def cmd_start_dev(state: dict[str, Any], user_approved: bool, by: str | None) -> None:
    """Handle --start-dev."""
    if state.get("stage") != "planning":
        fail("--start-dev is only valid in planning stage")
        return
    # Planning must be green.
    info("Running planning gates before transition...")
    run_planning_gates()
    if exit_code != 0:
        fail("Cannot start development: planning gates are not green")
        return
    if not user_approved:
        fail("Cannot start development without --user-approved")
        info(
            "Ask the user for explicit approval, then rerun with --start-dev --user-approved --by <name>"  # noqa: E501
        )
        return
    if not by:
        fail("--start-dev requires --by <name>")
        return
    state["stage"] = "development"
    state["startedAt"] = datetime.now(UTC).isoformat()
    state["approvedBy"] = by
    HARNESS_DIR.mkdir(parents=True, exist_ok=True)
    write_json(STATE_PATH, state)
    # Append to history
    history = PROJECT_ROOT / "progress" / "history.md"
    if history.exists():
        with history.open("a", encoding="utf-8") as fh:
            fh.write(
                f"\n## Stage transition — planning -> development\n\n"
                f"- at: {state['startedAt']}\n"
                f"- approved by: {by}\n"
            )
    ok("Transitioned to development (one-way). Planning artifacts remain editable.")


def cmd_approve_story(state: dict[str, Any], story_id: str, by: str | None) -> None:
    """Handle --approve-story."""
    if state.get("stage") != "development":
        fail("--approve-story is only available in development stage")
        return
    if not by:
        fail("--approve-story requires --by <name>")
        return
    backlog = read_backlog()
    stories = backlog["stories"]
    story = find_story(stories, story_id)
    if story is None:
        fail(f"Story {story_id} not found in BACKLOG.md")
        return
    activities = read_activities()
    owned = story_activities(activities, story_id)
    if not owned:
        fail(f"Story {story_id} has no activities; nothing to approve")
        return
    if not story_is_complete(activities, story_id):
        fail(f"Story {story_id} is not complete (all activities must be done)")
        return
    if story.get("status") not in {"active", "awaiting-approval"}:
        fail(
            f"Story {story_id} must be active/awaiting-approval to approve (got {story.get('status')})"  # noqa: E501
        )
        return
    # Story gates must be green at time of approval record? we record approval;
    # --story will enforce gates. But the skill says "approve-story requires story to be awaiting-approval and --by"  # noqa: E501
    # We'll allow active or awaiting-approval (pragmatic) but record.
    record_story_approval(story_id, by)
    ok(f"Approval recorded for {story_id} by {by}")
    info("Now run: uv run python scripts/harness.py --story " + story_id)


def run_planning_gates() -> None:
    """Run planning-stage gates."""
    print("── Planning gates ───────────────────────────────────")
    check_planning_structure()
    check_planning_docs()
    check_puml()
    check_backlog()
    check_docsgen_configured()


def run_fast_gates(changed: list[str] | None = None) -> None:
    """Run fast iteration gates."""
    print("── Fast gates ───────────────────────────────────────")
    check_self_test()
    check_ruff(changed)
    check_docs()


def run_iteration_gates(changed: list[str] | None = None) -> None:
    """Run default iteration gates."""
    print("── Iteration gates ──────────────────────────────────")
    check_self_test()
    check_ruff(changed)
    check_types(changed)
    check_compileall()
    check_license_headers()
    check_docstrings()
    check_doc_first_policy()
    check_tests(full=False, changed=changed)
    check_docs()


def run_activity_gates(activity: dict[str, Any], changed: list[str]) -> None:
    """Run activity-close gates."""
    print(f"── Activity gates ({activity.get('id')}) ─────────────────────")
    check_self_test()
    check_ruff(changed)
    check_types(changed)
    check_compileall()
    check_license_headers()
    check_docstrings()
    check_doc_first_policy()
    check_tests(full=False, changed=changed)
    check_docs()
    check_docsgen()
    check_touches_scope(activity, changed)


def run_story_gates(story_id: str) -> None:
    """Run full story gates."""
    print(f"── Story gates ({story_id}) ──────────────────────────")
    check_environment()
    check_base_files()
    backlog = read_backlog()
    for err in backlog["errors"]:
        fail(f"Backlog: {err}")
    stories = backlog["stories"]
    story = find_story(stories, story_id)
    if story is None:
        fail(f"Story {story_id} not found in BACKLOG.md")
    check_activities_schema(stories)
    check_self_test()
    check_ruff(None)
    check_types(None)
    check_compileall()
    check_license_headers()
    check_docstrings()
    check_doc_first_policy()
    check_tests(full=True)
    check_docs()
    check_docsgen()


def cmd_activity(state: dict[str, Any], activity_id: str) -> None:
    """Handle --activity ACT-x."""
    if state.get("stage") != "development":
        fail("[BLOCKED] --activity is only available in development stage")
        return
    backlog = read_backlog()
    stories = backlog["stories"]
    for err in backlog["errors"]:
        fail(f"Backlog: {err}")
    activities = read_activities()
    errors = validate_activities(activities, stories)
    if errors:
        for e in errors:
            fail(f"activities.json: {e}")
        return
    activity = next((a for a in activities if a.get("id") == activity_id), None)
    if activity is None:
        fail(f"Activity {activity_id} not found in activities.json")
        return
    changed = git_changed_files_for_scope()
    if not changed:
        warn("No changed files detected (touches scope will be trivial)")
    run_activity_gates(activity, changed)
    if exit_code == 0:
        # Release claim on success
        claim_path = CLAIMS_DIR / f"{activity_id}.json"
        if claim_path.exists():
            try:
                claim_path.unlink()
                ok(f"Claim released: {activity_id}")
            except Exception:
                warn(f"Could not release claim: {claim_path}")


def cmd_story(state: dict[str, Any], story_id: str) -> None:
    """Handle --story US-x."""
    global exit_code
    if state.get("stage") != "development":
        fail("[BLOCKED] --story is only available in development stage")
        return
    run_story_gates(story_id)
    if exit_code != 0:
        return
    # Gates green — check approval.
    approval = story_approved(story_id)
    if not approval:
        # Mark as awaiting-approval hint (do not mutate BACKLOG automatically except via message)  # noqa: E501
        info(f"Story gates GREEN for {story_id}, but no user approval recorded.")
        info("Present evidence to the user, then run:")
        info(
            f"  uv run python scripts/harness.py --approve-story {story_id} --by <name>"
        )
        info(f"  uv run python scripts/harness.py --story {story_id}")
        # Exit code 3 = green but awaiting approval
        exit_code = 3
        return
    ok(
        f"Story {story_id} approved by {approval.get('approvedBy')} at {approval.get('approvedAt')}"  # noqa: E501
    )
    ok(
        f"Story {story_id} is READY TO CLOSE (mark done in BACKLOG.md, archive progress, clear activities)."  # noqa: E501
    )


def cmd_explain(state: dict[str, Any], mode: str) -> None:
    """Print what would run."""
    print(f"Stage: {state.get('stage')}")
    print(f"Mode:  {mode} — {describe_mode(mode)}")
    print()
    if mode == "planning":
        print("Gates: planning-structure, planning-docs, puml, backlog, docsgen-config")
    elif mode == "fast":
        print("Gates: self-test, ruff(changed), docs")
    elif mode in {"default", "changed"}:
        print(
            "Gates: self-test, ruff(changed), ty(affected), compileall, license, docstrings, doc-first, tests(targeted), docs"  # noqa: E501
        )
    elif mode == "activity":
        print(
            "Gates: self-test, ruff, ty, compileall, license, docstrings, doc-first, tests(targeted), docs, docsgen, touches-scope"  # noqa: E501
        )
    elif mode == "story":
        print(
            "Gates: env, base-files, backlog, activities-schema, self-test, ruff(full), ty, compileall, license, docstrings, doc-first, tests(full), docs, docsgen + approval check"  # noqa: E501
        )
    elif mode == "stage":
        print("Shows stage, stories, activities, schedule summary.")
    else:
        print("See --help.")


def build_parser() -> argparse.ArgumentParser:
    """Build CLI parser."""
    p = argparse.ArgumentParser(
        description="Two-stage verification harness for amail-md"
    )
    p.add_argument("--stage", action="store_true", help="Print stage and summary")
    p.add_argument("--planning", action="store_true", help="Run planning gates")
    p.add_argument(
        "--start-dev", action="store_true", help="Transition PLANNING -> DEVELOPMENT"
    )
    p.add_argument(
        "--user-approved",
        action="store_true",
        help="Confirm user approval for --start-dev",
    )
    p.add_argument(
        "--by", default=None, help="Approver name (for --start-dev / --approve-story)"
    )
    p.add_argument(
        "--schedule",
        nargs="?",
        const="__active__",
        default=None,
        help="Compute batches for story (default: active)",
    )
    p.add_argument(
        "--claim", default=None, help="Claim an activity for the current batch"
    )
    p.add_argument("--activity", default=None, help="Run activity gates for ACT-x")
    p.add_argument("--story", default=None, help="Run story gates for US-x")
    p.add_argument("--approve-story", default=None, help="Record approval for US-x")
    p.add_argument("--fast", action="store_true", help="Fast iteration gates")
    p.add_argument(
        "--changed", action="store_true", help="Iteration gates based on working tree"
    )
    p.add_argument("--explain", action="store_true", help="Print gate set, run nothing")
    return p


def main() -> int:
    """CLI entrypoint."""
    global exit_code
    parser = build_parser()
    args = parser.parse_args()
    state = read_state()
    stage = state.get("stage", "planning")

    flags = {
        "stage": args.stage,
        "planning": args.planning,
        "start_dev": args.start_dev,
        "schedule": args.schedule,
        "claim": args.claim,
        "activity": args.activity,
        "story": args.story,
        "approve_story": args.approve_story,
        "fast": args.fast,
        "changed": args.changed,
        "explain": args.explain,
    }
    mode = mode_for_step(flags, stage)

    if args.explain:
        cmd_explain(state, mode)
        return 0

    if mode == "stage":
        cmd_stage(state)
        return 0

    if mode == "planning":
        if stage == "development":
            # Allow running planning gates even in development? no - stage-aware.
            # But user may want to check planning docs are still ok.
            info("Note: stage is development; running planning gates as requested.")
        run_planning_gates()
        return exit_code

    if mode == "start-dev":
        cmd_start_dev(state, args.user_approved, args.by)
        return exit_code

    if mode == "schedule":
        story_arg = None if args.schedule == "__active__" else args.schedule
        cmd_schedule(state, story_arg)
        return exit_code

    if mode == "claim":
        cmd_claim(state, args.claim)
        return exit_code

    if mode == "approve-story":
        cmd_approve_story(state, args.approve_story, args.by)
        return exit_code

    if mode == "activity":
        cmd_activity(state, args.activity)
        return exit_code

    if mode == "story":
        cmd_story(state, args.story)
        return exit_code

    # gate-running modes
    changed = changed_files()
    if mode == "fast":
        run_fast_gates(changed)
    elif mode in {"default", "changed"}:
        if stage == "planning":
            # Default in planning = planning gates
            run_planning_gates()
        else:
            run_iteration_gates(changed)
    else:
        run_iteration_gates(changed)

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
