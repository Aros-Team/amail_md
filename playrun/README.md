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

To test the browser playground against the real image instead, run from the
repository root:

```bash
task playrun
```

That builds the image below, starts it on <http://127.0.0.1:8080>, waits for
`/health` and serves the Vite playground on <http://localhost:5173> with
`VITE_PLAYGROUND_API_BASE` pointed at the container. The container is removed
when the dev server exits (`task playrun:down` cleans up manually).

## API usage

| Method | Path | Description |
|--------|------|-------------|
| `GET`  | `/health` | Returns `{"status": "ok"}` when the app is running. |
| `POST` | `/render` | Accepts `{"markdown": "..."}` and returns the rendered result. |

Render a document:

```bash
curl -s http://127.0.0.1:8000/render \
  -H "Content-Type: application/json" \
  -d '{"markdown": "# Hello\n\nThis is **bold**."}'
```

Response:

```json
{
  "html": "<!doctype html>...",
  "text": "# Hello\n\nThis is **bold**.",
  "meta": {"accent_color": "#2563eb"},
  "warnings": []
}
```

`html` is always present. `text`, `meta` and `warnings` mirror
`markdown_to_email(...)`; `warnings` is serialized as plain JSON objects.

Empty or whitespace-only Markdown is rejected with `400`. A missing or
non-string `markdown` field is rejected by request validation with `422`.

## CORS

The browser playground calls `POST /render` cross-origin, so the app installs
`CORSMiddleware`. The allowlist comes from `PLAYRUN_ALLOWED_ORIGINS`, a
comma-separated list. It defaults to
`http://localhost:5173,http://127.0.0.1:5173`; a blank value falls back to that
default. The middleware allows `GET`, `POST`, `OPTIONS` and the `Content-Type`
request header.

```bash
PLAYRUN_ALLOWED_ORIGINS=https://aros-team.github.io \
  uv run uvicorn playrun.app:app
```

## Docker

Build from the repository root so the image can install the library and its
`playrun` extra. The build is multi-stage: a `uv` builder compiles the
`amail-md-comrak` Rust extension and resolves the locked runtime dependencies
into a virtualenv, and a slim runtime image receives only that virtualenv plus
the `src` and `playrun` directories.

```bash
docker build -f playrun/Dockerfile -t amail-md-playrun .
```

### Build context

The image is always built from the **repository root** (`context: .` in CI),
because the Dockerfile copies `pyproject.toml`, `uv.lock`, `README.md`, `src/`,
`crates/` and `playrun/`. The root `.dockerignore` trims that context: it drops
VCS metadata, CI files, caches, the virtualenv, tests, docs, scripts and generated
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
`.github/workflows/playrun.yml`. **The workflow publishes only; it never
deploys.**

| Trigger | Behavior |
|---------|----------|
| Push to `main` touching `playrun/**`, `crates/comrak_parser/**`, `src/**`, `pyproject.toml`, `uv.lock`, `README.md`, `.dockerignore` or the workflow | Build and push |
| Pull request touching the same paths | Build only — the registry login is skipped and `push` is `false` |
| Manual `workflow_dispatch` | Build and push |

- **Image:** `ghcr.io/aros-team/amail-md-playrun` (the owner segment is
  lowercased from the repository owner at build time).
- **Tags:** `latest` plus an immutable commit SHA tag (`:<commit-sha>`).
- **Platform:** `linux/amd64`, which Cloud Run requires. The workflow publishes a
  single-platform manifest with provenance disabled (`provenance: false`), so the
  image needs no manifest-list handling.
- **Permissions:** `contents: read` and `packages: write`. The workflow
  authenticates with the repository's `GITHUB_TOKEN`; no registry credentials are
  stored in the repository.
- **Digest:** after a push, the workflow appends the image, the registry digest
  (`sha256:...`) and the tags to the run's job summary.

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

## Cloud Run deployment (user-owned)

The repository does **not** deploy the playground. Deployment to Google Cloud
Run is owned by the user or team that hosts the site; CI only builds and
publishes the container image. The steps below are a runbook, not automation.

### 1. Use the CI-published image (recommended)

Every push to `main` publishes `ghcr.io/aros-team/amail-md-playrun` tagged with
`latest` and the commit SHA. The job summary records the exact digest. Deploy a
SHA tag so the Cloud Run revision is reproducible:

```bash
IMAGE="ghcr.io/aros-team/amail-md-playrun:<commit-sha>"
```

The GHCR package must be reachable from Cloud Run: make it public, or configure
registry credentials for `ghcr.io` on the service. Another option is to mirror
the image into Artifact Registry.

### 1b. Build and push your own copy (optional)

Run from the repository root. The image is always built from the root context
(see [Build context](#build-context)).

```bash
# Variables used by the commands below.
PROJECT_ID=<gcp-project>
REGION=<region>
REPO=<artifact-registry-repo>
IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/amail-md-playrun:<tag>"

# Build, authenticate, push.
docker build -f playrun/Dockerfile -t "${IMAGE}" .
gcloud auth configure-docker "${REGION}-docker.pkg.dev"
docker push "${IMAGE}"
```

### 2. Deploy with an unauthenticated public endpoint

The browser calls the service from a static GitHub Pages site, so the endpoint
must be public. Set the CORS allowlist to the Pages origin at deploy time.

```bash
gcloud run deploy amail-md-playrun \
  --image "${IMAGE}" \
  --region "${REGION}" \
  --platform managed \
  --allow-unauthenticated \
  --port 8080 \
  --set-env-vars "PLAYRUN_ALLOWED_ORIGINS=https://aros-team.github.io"
```

- `--allow-unauthenticated` is required: the playground fetches the API from
  the browser, not from a backend.
- `PLAYRUN_ALLOWED_ORIGINS` must include every origin that serves the site
  (the Pages origin `https://aros-team.github.io`, plus any local or preview
  origin). The default only covers local Vite development.
- The container already listens on `8080`; keep `--port 8080` aligned with the
  Dockerfile.

After the first deploy, copy the service URL from the command output and check
liveness:

```bash
curl -s https://<service-url>/health
```

### 3. Point the site build at the service

`VITE_PLAYGROUND_API_BASE` is injected when the static site is built, not at
runtime. Use the deployed service URL (no trailing slash) and rebuild the site:

```bash
VITE_PLAYGROUND_API_BASE=https://<service-url> \
 SITE_BASE=/amail_md/ \
  npm run build
```

An empty `VITE_PLAYGROUND_API_BASE` is valid and leaves the playground on the
committed fixtures only.

> These commands are documentation for the site owner. The repository and its
> CI never run `gcloud` and store no Google Cloud credentials. The artifact
> layout, build order and the full set of site-side variables are documented in
> [`docs/hosting.md`](../docs/hosting.md).
