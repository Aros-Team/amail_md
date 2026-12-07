# amail-md web

Static playground and documentation entry point for `amail-md`. The playground
is served at `/`, the Zensical docs at `/docs/`, and both ship as one GitHub
Pages artifact. Rendering is described in ADR-013.

This directory is **build tooling only**. The Python package never imports Node
or the web app.

## Requirements

- Node.js 24+
- npm 11+

## Scripts

Run from `web/`:

```bash
npm install        # install dependencies (or `npm ci` with the lockfile)
npm run dev        # local dev server at http://localhost:5173
npm test           # Vitest, node environment (pure logic)
npm run typecheck  # tsc --noEmit
npm run build      # static production build into ../site/
npm run preview    # serve the production build locally
npm run check:links # verify site/ has no broken internal links
```

`npm run build` only bundles the app; run `npm test` and `npm run typecheck`
separately (CI runs all three). Build the app before Zensical so Vite's
`emptyOutDir` cannot wipe the docs; the full order is in
[`docs/hosting.md`](../docs/hosting.md).

## Base path

The Vite base is **`/amail_md/` for production builds** and **`/` during local
development**, matching the GitHub Pages project URL. Override it with the
`SITE_BASE` environment variable:

```bash
SITE_BASE=/ npm run build
```

Internal links are built from `import.meta.env.BASE_URL` through
`src/lib/paths.ts`; never hard-code a leading slash.

## Environment variables

| Variable | Used by | Meaning |
|---|---|---|
| `SITE_BASE` | Vite build | Overrides the site base. Defaults to `/amail_md/` for builds and `/` for dev. |
| `VITE_PLAYGROUND_API_BASE` | API client | Absolute `https://` base URL of the deployed `playrun` service. Empty means fixtures only. |

`VITE_PLAYGROUND_API_BASE` is injected at build time by
`src/lib/live.ts`; an empty value leaves the playground on the committed
fixtures. The service must allow the site origin through
`PLAYRUN_ALLOWED_ORIGINS` (see [`docs/hosting.md`](../docs/hosting.md)).

## Typography

The Studio design uses two **self-hosted** typefaces, declared with `@font-face`
at the top of `src/styles/tokens.css`:

| Family | File | Weights |
|---|---|---|
| Inter | `src/assets/fonts/InterVariable.woff2` | variable, `100 900` |
| JetBrains Mono | `src/assets/fonts/JetBrainsMono-Regular.woff2` | `400` |
| JetBrains Mono | `src/assets/fonts/JetBrainsMono-Medium.woff2` | `500` |

Every face uses `font-display: swap`, so text paints immediately with the
fallback stack and swaps in once the font loads. The `--font-sans` and
`--font-mono` tokens keep their fallbacks for exactly that first paint.

The fonts ship from this repository, not from Google Fonts:

- **Deterministic builds** — the same woff2 bytes are used offline and in CI, with
  no third-party fetch that can fail or change.
- **Privacy** — a self-hosted site makes no request to `fonts.googleapis.com` or
  `fonts.gstatic.com`, so no visitor IP is handed to a third party.
- **Reproducible screenshots** — headless captures always get the approved
  Inter/JetBrains Mono pair instead of a substituted serif.

Vite fingerprints each woff2 and prefixes it with the configured base
(`/amail_md/` in production, `/` in dev), so the CSS uses plain relative URLs and
never hard-codes the base path. The SIL Open Font License texts are committed
next to the fonts as `OFL-Inter.txt` and `OFL-JetBrainsMono.txt`.

Page typography comes from the `body` element plus the tokens above; only form
controls (`button`, `input`, `select`, `textarea`) use a `font: inherit` reset,
never `body`.

### Sample email typography

The eight playground samples deliberately use different email-safe font stacks,
so the per-sample theme frontmatter is visible in the preview. Every stack is a
system font family and downloads no web font.

| Sample | Body (`font_family`) | `h1` | `h2` |
| --- | --- | --- | --- |
| `newsletter` | Georgia, 'Times New Roman', serif | Georgia, 'Times New Roman', serif | Georgia, 'Times New Roman', serif |
| `welcome` | Verdana, Geneva, sans-serif | 'Palatino Linotype', 'Book Antiqua', Palatino, serif | 'Palatino Linotype', Palatino, serif |
| `product-launch` | 'Trebuchet MS', Helvetica, Arial, sans-serif | 'Arial Black', 'Arial Bold', Arial, sans-serif | 'Trebuchet MS', Helvetica, sans-serif |
| `transactional` | 'Courier New', Courier, monospace | Verdana, Geneva, sans-serif | Verdana, Geneva, sans-serif |
| `event-invite` | 'Palatino Linotype', 'Book Antiqua', Palatino, serif | 'Times New Roman', Times, serif | 'Palatino Linotype', Palatino, serif |
| `password-reset` | Tahoma, Verdana, 'Segoe UI', sans-serif | 'Lucida Sans Unicode', 'Lucida Grande', Geneva, sans-serif | Tahoma, Verdana, sans-serif |
| `gfm-showcase` | 'Courier New', Courier, monospace | 'Trebuchet MS', Helvetica, sans-serif | 'Trebuchet MS', Helvetica, sans-serif |
| `math` | Georgia, 'Times New Roman', serif | Georgia, 'Times New Roman', serif | Georgia, 'Times New Roman', serif |

`h1_font_family` and `h2_font_family` are set explicitly whenever a heading pair
differs from the body stack.

### Demo images

The sample hero images are committed as JPEG files under `web/public/images/`
(`newsletter.jpg`, `welcome.jpg`, `product-launch.jpg`, `transactional.jpg`,
`event-invite.jpg` and `password-reset.jpg`). Each sample references its image
with a relative path (`images/newsletter.jpg`) and sets
`resources-origin: "/amail_md/"` in its frontmatter, so the library rewrites the
`src` to `/amail_md/images/newsletter.jpg` to match the GitHub Pages base.

Vite copies `web/public/` verbatim into the build root, so the same files land in
`site/images/` and the built playground resolves them without a third-party
request. This is a demo convenience: a real campaign should set
`resources-origin` to an absolute public origin (for example
`https://example.com/`), because a receiving inbox cannot resolve the site's
relative base path.

Replace a demo image by overwriting the JPEG in `web/public/images/`; the built
site picks it up on the next `npm run build`.

## Structure

```text
web/
├── index.html            meta, theme bootstrap
├── scripts/check-links.mjs  post-build internal link checker
├── src/
│   ├── main.ts           mounts nav, hero, playground and footer
│   ├── lib/paths.ts      base-path joining, docs and repo links
│   ├── lib/live.ts       live RenderHandler factory from VITE_PLAYGROUND_API_BASE
│   ├── lib/theme.ts      light/dark resolution and persistence
│   ├── shell/            nav, hero and footer renderers
│   └── styles/           Studio tokens + shell styles
└── tests/                Vitest (node) tests for pure logic
```

The playground editor and preview mount inside `<main id="playground">`. Do not
add a UI framework or CSS framework.

## Samples

The first paint and outage fallback come from eight curated Markdown files in
`samples/` at the repository root. A Python exporter renders them with the real
library and writes `src/data/samples.generated.json`; the typed loader in
`src/data/samples.ts` exposes them as `samples`, `DEFAULT_SAMPLE_ID` and
`getSample(id)`.

The gallery ships eight samples: six real email types with deliberately
different palettes, plus two neutral technical showcases. Background, ink and
accent come from each file's theme frontmatter; the heading column names the
heading font stack.

| Sample | Type | Background | Ink | Accent | Headings | Hero image | Elements demonstrated |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `newsletter` | Monthly digest | `#FAFAF8` | `#151A1A` | `#0F766E` | Georgia serif | `images/newsletter.jpg` (office desks) | Two-column "What shipped" cards, pull quote, metrics table, CTA, footer note |
| `welcome` | Onboarding | `#F4F7FB` | `#0F1B2D` | `#D97706` | Palatino serif | `images/welcome.jpg` (team collaborating) | Numbered steps, two-column tips, CTA, help link |
| `product-launch` | Launch | `#F7F4EE` | `#1F2A24` | `#E76F51` | Arial Black + Trebuchet | `images/product-launch.jpg` (bright workspace) | Two benefit columns, spec table, quote, primary and secondary CTAs |
| `transactional` | Receipt | `#FFFFFF` | `#111827` | `#2563EB` | Verdana sans | `images/transactional.jpg` (storefront counter) | Slim hero, line-item table, shipping note, CTA, support link |
| `event-invite` | Invitation | `#FBF6F0` | `#2B1B1B` | `#9F1239` | Times + Palatino serif | `images/event-invite.jpg` (event stage) | Venue hero, When/Where columns, agenda table, RSVP button, closing note |
| `password-reset` | Security | `#F5F5F4` | `#1C1917` | `#65A30D` | Lucida + Tahoma sans | `images/password-reset.jpg` (security lock) | Security copy, reset button, expiry note, divider, support link |
| `gfm-showcase` | Technical | `#FAFAF8` | `#151A1A` | `#0F766E` | Trebuchet sans | None | GFM inline and block syntax, columns, spacer, code, footnote, CTA |
| `math` | Technical | `#FFFFFF` | `#151A1A` | `#0F766E` | Georgia serif | None | Inline and display math as email-safe HTML |

Calls to action on dark accents (teal, blue, burgundy) use white button text
via `{.button color="#FFFFFF"}`; amber, coral and lime keep the default dark
button text for contrast.

The demo shows the real email elements, not approximations. All six email types
open with a self-hosted hero image under `web/public/images/` and then combine
working `::: columns` / `::: column` layouts, `::: spacer` blocks, GFM tables,
quotes and buttons. `gfm-showcase` keeps the neutral technical tour and `math`
renders inline and display math as HTML with no images or external assets (see
[`docs/email-structure.md`](../docs/email-structure.md) and
[`docs/math.md`](../docs/math.md)). The committed fixture is always regenerated
from those sources with the real library, so the playground reflects actual
renderer output instead of a hand-written table.

Each sample's `text` field is the rendered plaintext produced by the library
(72-column prose, links as `text (URL)`, tab-separated tables, indented code),
not the Markdown source. The playground's **Text** tab shows that value.

From the repository root:

```bash
# Regenerate the committed fixture with the real library
uv run python scripts/export_playground_samples.py

# Fail (exit 1) if the committed fixture is stale, without rewriting it
uv run python scripts/export_playground_samples.py --check
```

Never edit `src/data/samples.generated.json` by hand. The field schema,
determinism rules and drift gate are defined in
`docs/planning/contracts.md` (Sample fixture contract).

## Playground interaction contract

The playground mounts into `<main id="playground">` and is composed from
DOM-free state/highlight/preview modules plus thin DOM renderers. Its behaviour
is fixed by the following contract:

- **Examples strip** — a visible strip of sample chips in fixture order, each
  showing its label and a palette dot; there is no separate gallery page or
  route. The strip is a single tab stop with `aria-pressed="true"` on the active
  chip; a click, Enter/Space on a focused chip, or Arrow/Home/End keys select a
  sample, and the strip scrolls horizontally on narrow screens. Selecting one
  replaces the editor with that sample's Markdown, resets the active tab to
  **Markdown**, clears the dirty flag and repaints the preview from the fixture.
  The selected device width is preserved.
- **Editable Markdown** — the left pane is a line-numbered editor. A transparent
  `<textarea>` sits over an escaped, highlighted `<pre>`; both share font metrics
  and scroll position so the caret and the highlight stay aligned. Editing marks
  the document dirty when it differs from the sample source.
- **Device toggle** — a segmented **Desktop / Mobile** control switches the
  preview frame between fluid width (`100%`) and a `375px` mobile width.
- **Tabs** — **Markdown**, **HTML** and **Text** share one tab list. Markdown is
  editable; HTML and Text are read-only views of the current render result.
  Text shows the rendered plaintext, not the Markdown source. The filename
  label follows the active tab (`.md`, `.html`, `.txt`).
- **Render** — the Render button, or `Ctrl`/`Cmd` + `Enter` from the editor,
  invokes the injected `RenderHandler`. Each run aborts the previous request
  through an `AbortController`, shows a busy state, and then updates the HTML,
  Text and warning views. Without a handler the action keeps the fixture and the
  status reads **Reference output**.
- **Copy / download** — the toolbar copies or downloads the active tab's content
  as `sampleId.md`, `sampleId.html` or `sampleId.txt`.
- **Sandboxed preview** — rendered email HTML is shown in an
  `<iframe sandbox="">` with **no** `allow-scripts` permission, plus
  `referrerpolicy="no-referrer"` and a descriptive `title`. The sandbox attribute
  is the security boundary: untrusted Markdown cannot run script in the site
  origin.
- **Status and warnings** — the status bar reports line count, UTF-8 byte size,
  render duration and state (`Reference output`, `Rendering…`, `Rendered in N ms`,
  or a failure notice). API warnings are listed above the status bar.
- **Handler boundary** — `mountPlayground(container, { samples, onRender? })`
  never imports the API client itself. `src/main.ts` supplies the handler from
  `src/lib/live.ts`, which receives `(markdown, signal)` and resolves with
  `{ html, text, warnings }`. Without a configured base the shell mounts with
  fixtures only.

## Design contract

- Warm paper `#FAFAF8`, surface `#FFFFFF`, ink `#151A1A`, muted `#64706F`,
  hairline `#E4E7E5`.
- One teal accent `#0F766E` with a soft tint `#E8F3F1`.
- 8px spacing grid, 16px card radius, 10px controls, one soft shadow on the
  workspace card.
- Light and dark themes via `[data-theme="dark"]`, persisted under
  `amail-md:theme`.
- Visible focus rings, skip link, landmark elements and
  `prefers-reduced-motion` support.
