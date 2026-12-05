# playrun

A small FastAPI playground for exercising `amail-md` over HTTP. It accepts
Markdown and returns the rendered email HTML, so you can try the library
without writing Python code.

`playrun` is optional: the base package never imports FastAPI. Its dependencies
(`fastapi` and `uvicorn`) are installed through the `playrun` extra.

## Local run

From the repository root:

```bash
uv sync --extra playrun
uv run uvicorn playrun.app:app --reload
```

The API listens on <http://127.0.0.1:8000>. Interactive docs are available at
<http://127.0.0.1:8000/docs>.

## API usage

| Method | Path | Description |
|--------|------|-------------|
| `GET`  | `/health` | Returns `{"status": "ok"}` when the app is running. |
| `POST` | `/render` | Accepts `{"markdown": "..."}` and returns `{"html": "..."}`. |

Render a document:

```bash
curl -s http://127.0.0.1:8000/render \
  -H "Content-Type: application/json" \
  -d '{"markdown": "# Hello\n\nThis is **bold**."}'
```

Response:

```json
{"html": "<!doctype html>..."}
```

Empty or whitespace-only Markdown is rejected with `400`. A missing or
non-string `markdown` field is rejected by request validation with `422`.

## Docker

Build from the repository root so the image can install the library and its
`playrun` extra. The build is multi-stage: a `uv` builder resolves the locked
runtime dependencies into a virtualenv, and a slim runtime image receives only
that virtualenv plus the `src` and `playrun` directories.

```bash
docker build -f playrun/Dockerfile -t amail-md-playrun .
```

### Build context

The image is always built from the **repository root** (`context: .` in CI),
because the Dockerfile copies `pyproject.toml`, `uv.lock`, `README.md`, `src/`
and `playrun/`. The root `.dockerignore` trims that context: it drops VCS
metadata, CI files, caches, the virtualenv, tests, docs, scripts and generated
sites, while keeping the packaging inputs the Dockerfile needs.

`playrun/.dockerignore` is **not** consulted for a root-context build; the root
`.dockerignore` is the authoritative filter. Building from another directory
(for example `docker build playrun/`) changes the context and the Dockerfile's
`COPY pyproject.toml`, `COPY src` and `COPY playrun` steps will not resolve.

Run the container:

```bash
docker run --rm -p 8080:8080 amail-md-playrun
```

The container serves `uvicorn playrun.app:app` on port `8080` as the non-root
`playrun` user (uid `10001`). Check it is up:

```bash
curl -s http://127.0.0.1:8080/health
```

## Published image (GHCR)

The image is published to GitHub Container Registry by
`.github/workflows/playrun.yml` on every push to `main` that touches the
playground, the library sources or the packaging files, and on manual
`workflow_dispatch`.

Image name: `ghcr.io/aros-team/amail-md-playrun` (the owner segment is
lowercased from the repository owner at build time).

Pull and run `latest`:

```bash
docker pull ghcr.io/aros-team/amail-md-playrun:latest
docker run --rm -p 8080:8080 ghcr.io/aros-team/amail-md-playrun:latest
```

Every build also publishes an immutable tag with the commit SHA:

```bash
docker pull ghcr.io/aros-team/amail-md-playrun:<commit-sha>
```

If the package is private, authenticate first:

```bash
echo "$GITHUB_TOKEN" | docker login ghcr.io -u <github-user> --password-stdin
```

The workflow authenticates with the repository's `GITHUB_TOKEN` and needs the
`contents: read` and `packages: write` permissions declared in the workflow.
No registry credentials are stored in the repository.
