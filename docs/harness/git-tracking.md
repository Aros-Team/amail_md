# Git Tracking Policy — amail-md

## Track

- Source: `src/`, `tests/`
- Planning foundation: `docs/planning/**`
- Harness contract/docs: `docs/harness/**`, `AGENTS.md`, `.opencode/agent/**`, `.opencode/plugins/**`, `opencode.json`
- Harness engine: `scripts/**`
- Project config: `pyproject.toml`, `uv.lock`, `.python-version`, `zensical.toml`, `.gitignore`, `.env.example`
- Backlog and stage: `BACKLOG.md`, `.harness/state.json`
- Durable progress: `progress/history.md`, `progress/explore/.gitkeep`
- Contributor docs: `docs/contributing/**`, `docs/*.md`, `README.md`, `LICENSE`, `NOTICE`

## Do not track

- Session/local plan state: `activities.json`, `progress/current.md`
- Harness runtime artifacts: `.harness/*` except `.harness/state.json`
- Generated docs/build output: `site/`, `docs/api/`, `docs/site/`
- Caches/venv: `.venv/`, `__pycache__/`, `.ruff_cache/`, `.pytest_cache/`, `.mypy_cache/`, `.ty_cache/`
- Secrets: `.env`, keys, credentials

## Verification

```bash
git check-ignore -v activities.json .harness/schedule.json progress/current.md
git check-ignore -v .harness/state.json
```
