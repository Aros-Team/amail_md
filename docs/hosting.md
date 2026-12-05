# Hosting

The playground and the documentation ship as **one GitHub Pages artifact**. There
is no separate deployment for the docs and no server-side component other than
the optional `playrun` API owned by the site operator.

| URL | What it serves |
|-----|----------------|
| `https://aros-team.github.io/amail_md/` | TypeScript playground (Vite bundle). |
| `https://aros-team.github.io/amail_md/docs/` | Zensical documentation. |

Both entry points cross-link: the playground navigation points at `docs/`, and
the docs home has a **Try the playground** link back to `../`.

## Artifact layout

Everything is written into a single `site/` directory:

```text
site/
├── index.html          # playground entry (Vite)
├── assets/             # playground JS/CSS bundle
└── docs/
    ├── index.html      # documentation home (Zensical)
    ├── assets/         # Zensical theme assets
    ├── search/         # client-side search index
    └── ...             # one directory per documentation page
```

The GitHub Pages workflow uploads `site/` as-is, so the artifact root maps to
`/amail_md/` and the docs subtree maps to `/amail_md/docs/`.

## Build order

The web app must be built **before** the docs. Vite owns `site/` and cleans it
(`emptyOutDir: true`); Zensical only writes `site/docs/`, so building the docs
first would leave them vulnerable to the next web build.

From the repository root:

```bash
# 1. Playground: tests, type check and static bundle into site/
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
# Playground at http://localhost:5173/
cd web && npm install && npm run dev

# Docs served by Zensical
uv run --group docs zensical serve
```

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
| `VITE_PLAYGROUND_API_BASE` | Site build | Absolute `https://` URL of the deployed `playrun` service, without a trailing slash. Empty means fixtures only. |
| `SITE_BASE` | Site build | Optional Vite base override. Defaults to `/amail_md/` for production builds and `/` in development. |

`VITE_PLAYGROUND_API_BASE` is baked into the bundle at build time. Changing the
Cloud Run URL requires rebuilding the site; it is not read at runtime.

```bash
PLAYRUN_ALLOWED_ORIGINS=https://aros-team.github.io \
  uv run uvicorn playrun.app:app

VITE_PLAYGROUND_API_BASE=https://<service-url> \
SITE_BASE=/amail_md/ \
  npm run build
```

## Deployment is user-owned

The repository does not deploy the playground. GitHub Actions builds the static
artifact and, separately, the `playrun` container image; Google Cloud Run
deployment, billing, CORS origins and rate limits belong to the site operator.
No Google Cloud credentials are stored in the repository and CI never runs
`gcloud`. The full container runbook lives in
[`playrun/README.md`](https://github.com/Aros-Team/amail_md/blob/main/playrun/README.md).
