# Hosting

The playground and the documentation ship as **one GitHub Pages artifact**. There
is no separate deployment for the docs and no server-side component other than
the optional `playrun` API owned by the site operator.

| URL | What it serves |
|-----|----------------|
| `https://aros-team.github.io/amail_md/` | Playground (Vite bundle). |
| `https://aros-team.github.io/amail_md/templates/` | Templates gallery (Vite bundle). |
| `https://aros-team.github.io/amail_md/docs/` | Zensical documentation. |

The playground is the site home. The three entry points cross-link: the site
navigation points at the gallery and the docs, the docs logo points at the
playground home, and the docs home has a **Try the playground** link back to
`../`.

## Theme

The documentation shares the playground accent (`#0F766E`): links, the header and
the rest of the theme chrome use the same teal in light and dark mode. The
Material default blue-violet palette is not used, so the docs and the playground
read as one product.

## Artifact layout

Everything is written into a single `site/` directory:

```text
site/
├── index.html          # playground entry (Vite)
├── templates/
│   └── index.html      # templates gallery (second Vite entry)
├── assets/             # playground/gallery JS/CSS bundle
└── docs/
    ├── index.html      # documentation home (Zensical)
    ├── assets/         # Zensical theme assets
    ├── search/         # client-side search index
    └── ...             # one directory per documentation page
```

The GitHub Pages workflow uploads `site/` as-is, so the artifact root maps to
`/amail_md/`, the gallery maps to `/amail_md/templates/` and the docs subtree
maps to `/amail_md/docs/`.

## Build order

The web app must be built **before** the docs. Vite owns `site/` and cleans it
(`emptyOutDir: true`); Zensical only writes `site/docs/`, so building the docs
first would leave them vulnerable to the next web build.

From the repository root:

```bash
# 1. Web app: playground and templates, tests, type check and static bundle into site/
cd web
npm ci
npm test
npm run typecheck
npm run build
cd ..

# 2. Docs: render Zensical into site/docs/
uv sync --group docs --group dev --frozen
uv run python scripts/export_playground_samples.py --check
uv run zensical build --clean --strict

# 3. Guard the artifact: no broken internal links
cd web
npm run check:links
```

`npm run check:links` walks every HTML file under `site/`, resolves `href`/`src`
values (including `/amail_md/...`) to on-disk files, tries the `.html` and
`/index.html` fallbacks, and exits non-zero with the offending page and link
when something is missing. It also checks that the docs home still links back to
the playground.

## Local development

The playground and the docs have separate dev servers:

```bash
# Playground at http://localhost:5173/ and templates at /templates/
cd web && npm install && npm run dev

# Docs served by Zensical
uv run --group docs zensical serve
```

To exercise the live render API locally, one command builds the `playrun`
image, starts the container on <http://127.0.0.1:8080> and serves the playground
against it:

```bash
task playrun
```

The task waits for `/health`, passes `VITE_PLAYGROUND_API_BASE` to the Vite dev
server and stops the container when the dev server exits. With the API
configured, the playground renders the first paint and every edit through the
container instead of showing only the committed fixtures. `task playrun:down`
stops a container left behind; `task playrun:image` only rebuilds the image.
`PLAYRUN_PORT` and `PLAYGROUND_PORT` can be overridden on the command line
(`task playrun PLAYRUN_PORT=8081`).

Use a production-like build when changing the base path or the cross-links:

```bash
cd web && npm run build && cd ..
uv run --group docs zensical build --clean --strict
cd web && npm run check:links
```

## Environment variables

| Variable | Set on | Meaning |
|----------|--------|---------|
| `PLAYRUN_ALLOWED_ORIGINS` | Cloud Run service | Comma-separated CORS allowlist. Production must include `https://aros-team.github.io` (plus any local or preview origin you use). |
| `PLAYGROUND_API_BASE` | GitHub Actions repository variable | Cloud Run service URL passed to `VITE_PLAYGROUND_API_BASE` by the docs workflow. Empty publishes fixtures only. |
| `VITE_PLAYGROUND_API_BASE` | Site build | Absolute `https://` URL of the deployed `playrun` service, without a trailing slash. Empty means fixtures only. |
| `SITE_BASE` | Site build | Optional Vite base override. Defaults to `/amail_md/` for production builds and `/` in development. |

`VITE_PLAYGROUND_API_BASE` is baked into the bundle at build time. Changing the
Cloud Run URL requires rebuilding the site; it is not read at runtime. In CI,
set the `PLAYGROUND_API_BASE` repository variable and rerun the **docs**
workflow:

```bash
gh variable set PLAYGROUND_API_BASE --body "https://<service-url>"
gh workflow run docs.yml
```

```bash
PLAYRUN_ALLOWED_ORIGINS=https://aros-team.github.io \
  uv run uvicorn playrun.app:app

VITE_PLAYGROUND_API_BASE=https://<service-url> \
SITE_BASE=/amail_md/ \
  npm run build
```

## Container image publishing (CI)

`.github/workflows/playrun.yml` publishes the `playrun` API image to the GitHub
Container Registry. **CI publishes only; it never deploys.** Google Cloud Run
deployment remains owned by the site operator (see below).

| Trigger | What runs |
|---------|-----------|
| Push to `main` touching `playrun/**`, `src/**`, `pyproject.toml`, `uv.lock`, `README.md`, `.dockerignore` or the workflow | Build and **publish** |
| Pull request touching the same paths | Build only — no registry login, no push |
| Manual `workflow_dispatch` | Build and **publish** |

- **Image:** `ghcr.io/aros-team/amail-md-playrun`. The owner segment is the
  lowercased repository owner, so a fork publishes into its own namespace.
- **Tags:** `latest` plus the immutable commit SHA (`:<commit-sha>`).
- **Platform:** `linux/amd64`, the architecture Cloud Run requires. The workflow
  publishes a single-platform manifest with provenance disabled
  (`provenance: false`), so the image needs no manifest-list handling.
- **Permissions:** the workflow token is limited to `contents: read` and
  `packages: write`. No registry secret is stored in the repository; the
  workflow authenticates with `GITHUB_TOKEN`.
- **Job summary:** after a push, the workflow appends the image reference, the
  registry digest (`sha256:...`) and the tags to the run's job summary, so the
  exact published artifact is auditable.

Cloud Run pulls the image directly. Deploy a specific build rather than
`latest`, so the revision is reproducible:

```bash
gcloud run deploy amail-md-playrun \
  --image ghcr.io/aros-team/amail-md-playrun:<commit-sha> \
  --region <region> \
  --platform managed \
  --allow-unauthenticated \
  --port 8080
```

The GHCR package must be reachable from Cloud Run: make it public, or configure
registry credentials for `ghcr.io` on the service (another option is to mirror
the image into Artifact Registry). The workflow never pushes to Artifact
Registry and never receives Google Cloud credentials.

## Deployment is user-owned

The repository does not deploy the playground. GitHub Actions builds the static
artifact and, separately, publishes the `playrun` container image to GHCR; it
never runs `gcloud`. Google Cloud Run deployment, billing, CORS origins and rate
limits belong to the site operator. No Google Cloud credentials are stored in
the repository. The full container runbook lives in
[`playrun/README.md`](https://github.com/Aros-Team/amail_md/blob/main/playrun/README.md).
