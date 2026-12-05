# ADR-013: Static web playground with a live `playrun` API and build-time fixtures

## Status

Accepted

## Date

2026-12-05

## Context

`amail-md` turns Markdown into email-safe HTML, but today the only way to see it
work is to install Python and run the library or the `amail-md` CLI. The
project needs a public, zero-install demo that also serves as the entry point to
the documentation. The library is Python plus Rust (comrak, mrml), so the
rendering pipeline cannot execute in a browser as-is.

The demo has to be cheap to host, available even when a backend is down, and
must not add Node.js to the runtime of the Python library. The visual direction
is already approved: a low-saturation "Studio" look with one teal accent, warm
neutrals, few elements and lots of space.

## Decision

Publish a single static GitHub Pages artifact built from this repository:

- The **playground lives at `/`** and the existing Zensical docs move to
  **`/docs/`**, with cross-links in both directions.
- The playground is a **TypeScript vanilla** application bundled by Vite. No UI
  framework and no CSS framework. Node 24 is a build-time tool only; the
  published Python package never depends on it.
- The primary render path is **live**: the browser calls the public `playrun`
  FastAPI service (`POST /render`) deployed by the user on **GCP Cloud Run**.
  The endpoint is injected at build time through
  `VITE_PLAYGROUND_API_BASE`.
- **Generated fixtures are the first paint and the outage fallback.** A Python
  exporter calls the real library (`markdown_to_email`) at build time and writes
  deterministic JSON samples into the web bundle. If the API is unreachable,
  times out or returns an error, the playground keeps working with fixtures and
  shows an actionable message.
- Generated email HTML is rendered inside a **sandboxed iframe** without
  `allow-scripts`, so user Markdown cannot execute script in the site origin.
- CI fails when the committed fixtures differ from a fresh export, so the
  fallback cannot silently drift from the library.

This decision covers the site layout, the rendering strategy and the build
contract. It does not cover the editor interaction details (ACT-03) or the
deployment runbook (ACT-04/ACT-05), which are documented separately.

## Consequences

Positive:

- Anyone can try `amail-md` without Python, and the demo and the docs share one
  Pages deployment and one URL.
- Static hosting is cheap and the site stays useful when Cloud Run is cold,
  over quota or down.
- The real Python library remains the single source of truth for rendering:
  fixtures are generated from it, and the live path runs the same code.
- No framework or Node runtime leaks into the library; the public Python
  surface is unchanged.
- The sandboxed iframe keeps untrusted Markdown away from the site origin.

Negative / trade-offs:

- **Node is required to build the site**, not to use the library. The docs CI
  job gains an npm install and build step.
- **CORS** must allow the Pages origin on the Cloud Run service; the
  `PLAYRUN_ALLOWED_ORIGINS` allowlist is part of the contract.
- **Fixture drift** is a new failure mode. It is contained by regenerating in
  CI and failing on a non-empty diff.
- The **public API can be abused**. The deployment needs request limits,
  timeouts and Cloud Run rate controls; the playground degrades to fixtures
  instead of breaking.
- The user owns the Cloud Run deployment and its billing. The repository only
  documents the configuration.
- The live path adds latency compared with fixtures, so the UI must render the
  fixture first and treat the API response as an enhancement.

## Alternatives considered

- **Port the pipeline to WebAssembly (Pyodide/WASM).** Keeps everything static
  and private, but requires shipping Python and the Rust/PyO3 extension to the
  browser, with a large payload, long cold start and a parity risk against the
  native build. Rejected for the first version.
- **Static fixtures only.** Simplest and cheapest, but the playground would not
  demonstrate the live library and would go stale between releases. Rejected as
  the primary path; it remains the fallback.
- **Always-on backend as the only renderer.** Removes fixture drift but makes
  the demo depend on uptime, budget and rate limits for every page load.
  Rejected as the primary path.
- **A full SPA framework (React/Vue/Svelte).** Handles state well, but adds a
  dependency and bundle weight for a page with one screen and a handful of
  controls. Rejected in favor of vanilla TypeScript.

## Links

- Story: `US-020` — Playground web (TypeScript vanilla) integrado con la
  documentación en GitHub Pages.
- Related: ADR-004 (documentation site), ADR-011 (comrak/PyO3 parser).
- Design reference: `progress/assets/us-020-playground-studio.png`.
