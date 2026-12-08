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

The ten playground samples deliberately use different email-safe font stacks,
so the per-sample theme frontmatter is visible in the preview. Every stack is a
system font family and downloads no web font.

| Sample | Body (`font_family`) | `h1` | `h2` |
| --- | --- | --- | --- |
| `newsletter` | Georgia, 'Times New Roman', serif | Georgia, 'Times New Roman', serif | Georgia, 'Times New Roman', serif |
| `account-activation` | Verdana, Geneva, sans-serif | 'Palatino Linotype', 'Book Antiqua', Palatino, serif | 'Palatino Linotype', Palatino, serif |
| `banking-code` | Tahoma, Verdana, 'Segoe UI', sans-serif | Verdana, Geneva, sans-serif | Verdana, Geneva, sans-serif |
| `invoice` | 'Courier New', Courier, monospace | Verdana, Geneva, sans-serif | Verdana, Geneva, sans-serif |
| `bank-statement` | Tahoma, Verdana, 'Segoe UI', sans-serif | Verdana, Geneva, sans-serif | Verdana, Geneva, sans-serif |
| `password-reset` | Tahoma, Verdana, 'Segoe UI', sans-serif | 'Lucida Sans Unicode', 'Lucida Grande', Geneva, sans-serif | Tahoma, Verdana, sans-serif |
| `event-invite` | 'Palatino Linotype', 'Book Antiqua', Palatino, serif | 'Times New Roman', Times, serif | 'Palatino Linotype', Palatino, serif |
| `product-launch` | 'Trebuchet MS', Helvetica, Arial, sans-serif | 'Arial Black', 'Arial Bold', Arial, sans-serif | 'Trebuchet MS', Helvetica, sans-serif |
| `gfm-showcase` | 'Courier New', Courier, monospace | 'Trebuchet MS', Helvetica, sans-serif | 'Trebuchet MS', Helvetica, sans-serif |
| `math` | Georgia, 'Times New Roman', serif | Georgia, 'Times New Roman', serif | Georgia, 'Times New Roman', serif |

`h1_font_family` and `h2_font_family` are set explicitly whenever a heading pair
differs from the body stack. Both bank samples pair a Tahoma body with Verdana
headings: `banking-code` and `bank-statement` keep the same body and heading
stacks so their transactional layouts read as a single, quiet family.

### Sample surfaces (Theme v2)

Theme v2 wraps every message in a single card. The page is painted with
`background_color`; the card uses `surface_color` with a `1px solid
border_color` border, a `12px` radius (`content_radius`) and `32px` padding
(`content_padding`). Every sample sets `surface_color: "#FFFFFF"` so the content
card stays white, and most paint a tinted `background_color` behind it. The two
bank samples share a slate palette (`#F1F5F9` page, `#FFFFFF` card, `#E2E8F0`
border, `#0F172A` ink, `#64748B` muted copy) and a single bank-blue accent
(`#1D4ED8`) so the code and statement messages read as one brand.

Tokens live directly at the top of each sample's frontmatter (or in the
`config` mapping when rendering through the API). Omit a token to inherit the
Theme v2 default: `17px`/`1.65` body, `30px` h1, `#111827` text, `#E5E7EB`
borders, `#F9FAFB` table headers, `#F3F4F6` code and `#0F766E` accents. Cards
inside the outer wrapper use `card_padding: 24px`, and tables use
`table_cell_padding: 12px 14px` with `600`-weight header cells. The full token
list and rendering semantics are in
[`docs/planning/contracts.md`](../docs/planning/contracts.md#theme-v2).

#### Bank email structures

Both bank samples share the slate palette, Tahoma body and Verdana headings
above, and each sets `h1_size: "28px"`, `border_radius: "10px"` and a narrow
`content_width` so the transactional copy reads as a clean bank email instead of
a terminal or a spreadsheet. They follow the structure of a real bank email: a
small transparent wordmark at the top, one clear event, minimal sensitive data,
a single primary action and a contact/legal footer. They also share the
fictional **Northstar Bank** identity described below.

Both layouts use the `card` and `callout` containers instead of bare tables and
blockquotes. A `card` is a rounded, bordered surface (1px `border_color`,
`content_radius` and `card_padding`), and a `callout` is a tinted notice with a
4px left border: `warning` is `#FFFBEB`/`#B45309` and `info` is
`#F8FAFC`/`accent_color` (here the bank-blue `#1D4ED8`).

- **`banking-code`** — light and code-first, never monospace body copy. A short
  `# Your sign-in code` title and one-sentence intro lead into a `::: card`
  that groups the one-column code table (centered `**482 913**` header cell)
  with the expiry line. A `::: callout warning` with the plain security copy
  follows, then a support line, a divider and the shared footer; there is no
  fenced code block and no blockquote.

  ```markdown
  ::: card
  | **482 913** |
  | :---: |

  The code expires in 10 minutes and works only once.
  :::

  ::: callout warning
  Security check: our team will never call or message you asking for this code.
  If you didn't try to sign in, ignore this email and change your password.
  :::
  ```

- **`bank-statement`** — a **notification**, not a transaction dump. It opens
  with the transparent wordmark, a `# February statement` heading and an
  account/period line (`Checking •••• 4242 · 1–29 February 2026`). Three
  `::: kpis` tiles summarise the money at a glance: the available balance, the
  money in and the money out. The 24px values stay on one line, so
  `$4,905.20` fits its tile. A `## Spending by category` section follows with a
  `::: chart` of four categories (groceries, dining, transport, shopping),
  rendered as proportional accent bars in an email-safe table with no image or
  SVG. A single bank-blue `View statement` button is the only action. A
  `::: callout info` carries the “If you see an entry you don't recognize…”
  note, and a divider plus the shared footer close the email; the individual
  transactions stay in the statement itself.

  ```markdown
  Checking •••• 4242 · 1–29 February 2026

  ::: kpis
  - Available balance: $4,905.20
  - Money in: $3,120.00
  - Money out: $1,840.35
  :::

  ## Spending by category

  ::: chart
  - Groceries: 420
  - Dining: 260
  - Transport: 180
  - Shopping: 340
  :::

  [View statement](https://example.com/statements/2026-02){.button color="#FFFFFF"}

  ::: callout info
  If you see an entry you don't recognize, contact support through the app.
  :::
  ```

The shared footer is the same on both messages:

- `Northstar Bank · 123 Market Street, Springfield`
- `support@northstar.example` linked to `https://example.com/support`
- `This is an automated service message. Do not reply.`

#### Northstar Bank brand

The two bank samples carry a shared **fictional** identity, Northstar Bank. It
is not a real institution; the name, mark and palette exist only to show how a
transactional email can keep a consistent brand without a real logo or
trademark.

- The logo is a self-hosted PNG, `web/public/images/northstar-logo.png`
  (1100×160, RGBA) on a **fully transparent canvas**: a gold `#C8A24A`
  compass/star mark, the navy `#0B1B33` `NORTHSTAR` wordmark and a spaced gold
  `BANK` line. There is no background block or banner; only the mark and type
  are painted. The visible lockup sits at the left of the canvas (about 600px of
  the 1100px width), so it renders roughly 250–300px wide when the message is
  shown at ~550px.
- Both bank samples open with it, before the `h1`:
  `![Northstar Bank](images/northstar-logo.png)`. The source is relative and
  resolved through `resources-origin: "/amail_md/"` to
  `/amail_md/images/northstar-logo.png`, exactly like the hero images.
- Both samples close with the shared contact and legal footer above.
- The mark uses only the slate palette plus navy `#0B1B33` and gold `#C8A24A`,
  so it references no external asset and no real bank.

### Demo images

The sample hero images are committed as JPEG files under `web/public/images/`
(`newsletter.jpg`, `account-activation.jpg`, `product-launch.jpg`,
`event-invite.jpg` and `password-reset.jpg`). Each sample that shows a hero
references it with a relative path (`images/newsletter.jpg`) and sets
`resources-origin: "/amail_md/"` in its frontmatter, so the library rewrites the
`src` to `/amail_md/images/newsletter.jpg` to match the GitHub Pages base.
`account-activation` reuses the former onboarding photo. The two bank samples
show the self-hosted Northstar Bank transparent wordmark instead of a hero, and
`invoice` is the only utility layout with no image. `banking-code` and `bank-statement`
set `resources-origin: "/amail_md/"` so their logo resolves to
`/amail_md/images/northstar-logo.png`; `invoice` sets no origin.

Vite copies `web/public/` verbatim into the build root, so the same files land in
`site/images/` and the built playground resolves them without a third-party
request. This is a demo convenience: a real campaign should set
`resources-origin` to an absolute public origin (for example
`https://example.com/`), because a receiving inbox cannot resolve the site's
relative base path.

Replace a demo image by overwriting the JPEG/PNG in `web/public/images/`; the
built site picks it up on the next `npm run build`.

## Structure

```text
web/
├── index.html            playground entry: meta and theme bootstrap
├── templates/index.html  templates gallery entry
├── scripts/check-links.mjs  post-build internal link checker
├── src/
│   ├── main.ts           mounts nav, hero, playground and footer
│   ├── templates.ts      renders the template gallery
│   ├── lib/paths.ts      base-path joining, docs, templates and repo links
│   ├── lib/live.ts       live RenderHandler factory from VITE_PLAYGROUND_API_BASE
│   ├── lib/theme.ts      light/dark resolution and persistence
│   ├── shell/            nav, hero, footer and shared theme bootstrap
│   └── styles/           Studio tokens + shell, playground and templates styles
└── tests/                Vitest (node) tests for pure logic
```

The playground editor and preview mount inside `<main id="playground">`, and the
gallery inside `<main id="templates">`. Do not add a UI framework or CSS
framework.

## Samples

The first paint and outage fallback come from ten curated Markdown files in
`samples/` at the repository root. A Python exporter renders them with the real
library and writes `src/data/samples.generated.json`; the typed loader in
`src/data/samples.ts` exposes them as `samples`, `DEFAULT_SAMPLE_ID` and
`getSample(id)`.

The gallery ships ten samples in a fixed order: five **utility** emails with
genuinely different transactional layouts, three **marketing** emails that stay
hero-led, and two neutral **technical** showcases. Page background, ink and
accent come from each file's theme frontmatter; the fonts column names the body
and heading stacks.

| Sample | Type | Structure | Page background | Ink | Accent | Fonts | Hero image |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `newsletter` | Marketing — editorial digest | Hero, two-column "What shipped", pull quote, metrics table, `## Open rate trend` `::: sparkline`, CTA, footer note | `#FAFAF8` | `#151A1A` | `#0F766E` | Georgia body, h1 and h2 | `images/newsletter.jpg` (office desks) |
| `account-activation` | Utility — activation | Hero, single centered column, intro, `::: steps` tracker (account created → verify email → profile → write), Verify email CTA, fallback link, expiry note; no columns, no table | `#F4F7FB` | `#0F1B2D` | `#2563EB` | Verdana body, Palatino headings | `images/account-activation.jpg` (team at a laptop) |
| `banking-code` | Utility — one-time code | Light theme, transparent Northstar wordmark, short sign-in-code heading, one-sentence intro, `::: card` code box plus expiry, `::: callout warning` security copy, support line, contact/legal footer; no columns, no blockquote | `#F1F5F9` | `#0F172A` | `#1D4ED8` | Tahoma body, Verdana headings | `images/northstar-logo.png` (transparent wordmark) |
| `invoice` | Utility — invoice | Invoice number, two-column Bill to / Payment, line-item table with right-aligned amounts, total row, Paid note, download button; no image | `#FFFFFF` | `#111827` | `#B45309` | Courier New body, Verdana headings | None |
| `bank-statement` | Utility — statement notification | Transparent Northstar wordmark, short February-statement heading, account/period line, three `::: kpis` tiles (available balance, money in, money out), `## Spending by category` `::: chart`, one View statement button, `::: callout info` security note, contact/legal footer; no summary table, no transactions table, no columns | `#F1F5F9` | `#0F172A` | `#1D4ED8` | Tahoma body, Verdana headings | `images/northstar-logo.png` (transparent wordmark) |
| `password-reset` | Utility — security | Hero, reset button, expiry note, divider, safety note, support link; no columns, no table | `#F5F5F4` | `#1C1917` | `#65A30D` | Tahoma body, Lucida h1 | `images/password-reset.jpg` (padlock) |
| `event-invite` | Marketing — invitation | Hero, When/Where columns, agenda table, RSVP button, closing note | `#FBF6F0` | `#2B1B1B` | `#9F1239` | Palatino body, Times h1 | `images/event-invite.jpg` (event stage) |
| `product-launch` | Marketing — launch | Hero, benefit columns, feature table, testimonial quote, `::: rating 5` five-star block, primary and secondary CTAs | `#F7F4EE` | `#1F2A24` | `#E76F51` | Trebuchet body, Arial Black h1 | `images/product-launch.jpg` (bright workspace) |
| `gfm-showcase` | Technical — reference | GFM inline and block syntax, columns, spacer, code, footnote, CTA | `#FAFAF8` | `#151A1A` | `#0F766E` | Courier New body, Trebuchet headings | None |
| `math` | Technical — reference | Inline and display math as email-safe HTML | `#FFFFFF` | `#151A1A` | `#0F766E` | Georgia body, h1 and h2 | None |

The **utility** layouts are the point of the gallery: `account-activation` is a
single centered column with a `::: steps` tracker, `banking-code` is a light
code-first message with its code box and expiry inside a `card` and a warning
`callout`, `invoice` is a two-column data table, `bank-statement` is a statement
notification with `::: kpis` tiles, an info `callout` and one action, and
`password-reset` is a minimal security note. The **marketing** samples
(`newsletter`, `event-invite`, `product-launch`) keep the hero-plus-columns
structure, and `product-launch` adds a `::: rating 5` block; the **technical**
references (`gfm-showcase`, `math`) tour the renderer primitives.

Calls to action on dark accents (teal, blue, amber `#B45309`, burgundy,
emerald) use white button text via `{.button color="#FFFFFF"}`; coral and lime
keep the default dark button text for contrast.

The demo shows the real email elements, not approximations. The hero samples
open with a self-hosted image under `web/public/images/` and combine working
`::: columns` / `::: column` layouts, `::: spacer`, `::: card`, `::: callout`
blocks, `::: kpis` tiles, `::: chart` bars, `::: sparkline` trends,
`::: steps` trackers, `::: rating` stars, GFM tables,
quotes, fenced code and buttons; the data-table utilities show right-aligned
amounts without any image. `gfm-showcase` keeps the neutral technical tour and
`math` renders inline and display math as HTML with no images or external assets
(see [`docs/email-structure.md`](../docs/email-structure.md) and
[`docs/math.md`](../docs/math.md)). The committed fixture is always regenerated
from those sources with the real library, so the playground reflects actual
renderer output instead of a hand-written table.

Each sample's `text` field is the rendered plaintext produced by the library
(72-column prose, links as `text (URL)`, tab-separated tables, indented code),
not the Markdown source. The playground's **Text** tab shows that value.

Blockquote text renders as plain text with no inline Markdown: `**bold**` or
`[a link](…)` authored inside a `>` block appear literally, asterisks and all.
Warning and security copy in a blockquote must therefore be written as plain
prose (for example `> Security check: …`) instead of using emphasis or link
syntax.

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

The site has two routes: the playground at `/` and the templates gallery at
`/templates/`. The docs live at `/docs/`. The playground mounts into
`<main id="playground">` and is composed from DOM-free state/highlight/preview
modules plus thin DOM renderers. Its behaviour is fixed by the following
contract:

- **Single template** — the playground edits one template at a time. `/?template=<id>`
  loads a curated sample; an unknown or missing id falls back to the default
  sample. The template gallery is the only sample selector.
- **Editable Markdown** — the left pane is a line-numbered editor. A transparent
  `<textarea>` sits over an escaped, highlighted `<pre>`; both share font metrics
  and scroll position so the caret and the highlight stay aligned. Editing marks
  the document dirty when it differs from the sample source. When a handler is
  configured, edits are re-rendered live after a 300 ms quiet period, aborting
  any request that is still in flight. An empty editor clears the preview instead
  of calling the API.
- **Device toggle** — the **Desktop / Mobile** segmented control lives in the
  preview header and switches the preview frame between fluid width (`100%`) and
  a `375px` mobile width.
- **Tabs** — **Markdown**, **HTML** and **Text** share one tab list. Markdown is
  editable; HTML and Text are read-only views of the current render result.
  Text shows the rendered plaintext, not the Markdown source. The filename
  label follows the active tab (`.md`, `.html`, `.txt`).
- **Render** — the Render button, or `Ctrl`/`Cmd` + `Enter` from the editor,
  invokes the injected `RenderHandler`. Each run aborts the previous request
  through an `AbortController`, shows a busy state, and then updates the HTML,
  Text and warning views. With a handler configured, the first paint is followed
  by a live render and the selected template is re-rendered from the API; without
  a handler the action keeps the fixture and the status reads **Reference
  output**.
- **Copy / download** — the toolbar copies or downloads the active tab's content
  as `sampleId.md`, `sampleId.html` or `sampleId.txt`.
- **Sandboxed preview** — rendered email HTML is shown in an
  `<iframe sandbox="allow-popups allow-popups-to-escape-sandbox">` with **no**
  `allow-scripts`, `allow-same-origin`, `allow-forms` or `allow-top-navigation`
  permission, plus `referrerpolicy="no-referrer"` and a descriptive `title`.
  The injected document declares `<base target="_blank">`, so a link opens in a
  new tab instead of replacing the preview. The sandbox attribute is the
  security boundary: untrusted Markdown cannot run script in the site origin.
- **Status and warnings** — the status bar reports line count, UTF-8 byte size,
  render duration and state (`Reference output`, `Rendering…`, `Rendered in N ms`,
  `Nothing to render`, or a failure notice). API warnings are listed above the
  status bar.
- **Handler boundary** — `mountPlayground(container, { samples, initialSampleId?, onRender? })`
  never imports the API client itself. `src/main.ts` supplies the handler from
  `src/lib/live.ts`, which receives `(markdown, signal)` and resolves with
  `{ html, text, warnings }`. Without a configured base the shell mounts with
  fixtures only.

## Templates page

`templates/index.html` is a second Vite entry. It renders one card per curated
sample with the sample's theme colours, label and description, and links to
`/?template=<id>`. The page reuses the shared navigation, theme toggle and
footer; the gallery markup lives in `src/templates.ts` and
`src/styles/templates.css`.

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
