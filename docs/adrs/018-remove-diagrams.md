# ADR-018: Remove the Mermaid diagram subsystem, keep HTML-only math

## Status

Accepted

## Date

2026-12-07

## Context

ADR-017 added two source-level Markdown constructs to the email pipeline: math
(inline `$...$` and display `$$...$$`) and simple flow diagrams written in a
```` ```mermaid ```` fence. Both render as email-safe HTML without images, SVG,
MathML, data URIs, stylesheets, scripts, Node or a browser.

The math part has proven useful and stable. The diagram part has not:

- The renderer can only approximate a flowchart. Without CSS transforms or SVG it
  draws boxes as table cells and arrows as Unicode glyphs (`↓`, `→`), prefixes
  decision labels with `◇` and flattens any non-tree graph into an edge list. The
  result is readable, but it is **not good enough** to publish: it does not look
  like the Mermaid the author wrote, and readers expect Mermaid quality.
- It carries a disproportionate amount of fragile surface for that result: a
  bespoke grammar and parser, a tree/edge-list layout policy, a `Diagram` model,
  a segmenter builder, an MJML node, a plaintext renderer, a fence dispatch that
  intercepts `mermaid` before `Code`, a dedicated test suite, a user-guide
  section, a contract section and a playground sample.
- The subset is strict and silently falls back to a code block on any unsupported
  construct, so authors frequently lose the drawing without a warning. That
  failure mode is hard to explain and easy to hit.

Math does not share these problems: its subset is small and predictable, its
output is close to what authors expect, and it reuses the existing inline model.
The cost of keeping diagrams is not justified by the value it returns.

## Decision

Remove the entire Mermaid diagram subsystem and keep HTML-only math.

Removed:

- The `Diagram` `EmailStructure` element and its public type/exports.
- The diagram parser and renderer (the `mermaid` grammar, tree/edge-list layout
  policy and table-grid HTML builder).
- The `Diagram` MJML node and its registry entry.
- The `Diagram` plaintext renderer and its registry entry.
- The fence dispatch that turned a `mermaid` fence into a `Diagram` before the
  generic `Code` builder.
- The diagram tests, the user-guide diagram sections, the diagram contract and
  example sections, and the playground sample that shows a diagram.

Kept unchanged:

- All math behavior from ADR-017: inline `$...$` and display `$$...$$` detection,
  the supported TeX subset, the `MathBlock` element, the inline `data-tex`
  wrapper, the display wrapper and the plaintext math renderer.

A ```` ```mermaid ```` fence is now an **ordinary fenced code block**. Its
language is `mermaid`, which is not in the highlight allowlist, so it renders as
plain `<pre><code>` with the source intact (and the usual unsupported-language
warning), exactly like any other unknown language.

## Consequences

Positive:

- One less element type in `EmailStructure` and in both the segmenter and MJML
  registries: fewer places that must stay in sync when an element changes.
- One less parser, layout algorithm, renderer and test suite to maintain.
- No silent, unexplained loss of a drawing: a `mermaid` fence behaves like any
  other code block, so its content is always preserved and visible.
- The library keeps its no-images, no-SVG, no-Node and deterministic-output
  promises; math still satisfies them.

Negative / trade-offs:

- Users who want a flow diagram in an email must now paste it as a code block,
  link to an external image, or describe it in text. The library no longer draws
  it.
- The playground sample that demonstrated diagrams is removed, so there is one
  fewer showcase.
- The docs, contract and ADR-017 now describe a feature that no longer exists;
  ADR-017 is marked as superseded rather than rewritten so its history stays
  intact.

### Guarantee

Math continues to satisfy the ADR-017 guarantee: the pipeline must never emit
`<img>`, `<svg>`, `<math>`, `<object>`, `<embed>`, `<iframe>`, `<style>`,
`<link>` or `<script>`, a `data:` URI, an external `src`, or CSS `url()`,
`@import`, `position`, `flex` or `grid`. The removal of diagrams does not relax
this promise.

## Alternatives considered

- **Improve the diagram renderer.** Rejected: email-safe tables and glyphs cannot
  approach Mermaid quality. Better layouts would still look like a table, and the
  effort would grow the fragile surface instead of shrinking it.
- **Render diagrams with an external renderer (mermaid-cli / Node to SVG or PNG,
  then embed or link).** Rejected: it needs Node, SVG or hosted images, which
  breaks the no-Node, no-SVG and no-image guarantees and is invisible in clients
  that block images.
- **Keep diagrams exactly as they are.** Rejected: the output is not good enough
  and the maintenance cost (parser, layout, node, plaintext, tests, docs) is high
  for the value returned.
- **Keep diagrams behind an opt-in flag.** Rejected: it preserves the whole
  fragile surface and the maintenance burden for a feature that is not worth
  keeping at all.

## Links

- Story: `US-023` — remove the Mermaid diagram module, keep math.
- Supersedes the **diagram** parts of
  [ADR-017](017-math-and-diagrams.md); the math parts of ADR-017 remain in force.
- Related: ADR-012 (inline HTML model), ADR-015 (comrak is the only parser),
  ADR-016 (plaintext policy).
- Contract: [`docs/planning/contracts.md`](../planning/contracts.md).
- User guide: [`docs/math.md`](../math.md).
