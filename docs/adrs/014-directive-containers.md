# ADR-014: Parse `:::` directive containers in both parsers and normalize to one token contract

## Status

Accepted

## Date

2026-12-05

## Context

`docs/email-structure.md` documents three email-only block elements written as
`:::` directives: `spacer`, `columns` and `column`. The library already ships
segmenter builders (`build_spacer`, `build_columns`) and MJML nodes for them,
but neither parser emits directive tokens:

- the comrak adapter returns the normal Markdown AST, so `::: spacer` and
  `::: columns` become ordinary paragraphs;
- the markdown-it fallback has no container plugin enabled;
- consequently the builders are reachable only from hand-built tokens, and
  real documents render the literal `:::` lines while the documented elements
  never appear.

The gap is not cosmetic. The directive syntax is part of the public email
surface, the playground samples are supposed to demonstrate it, and the
documented output is wrong today. We need the two parsers to agree on one
token shape so that the segmenter, renderer and linter can be written once.

ADR-010 already establishes `GenericToken` as the parser-agnostic boundary, and
ADR-011 makes comrak the default parser with markdown-it as the fallback. This
decision extends both parsers to produce the same directive tokens.

## Decision

Parse `:::` directives in **both** parsers and normalize them to a single
`GenericToken` contract:

- the **comrak** crate (`crates/comrak_parser`) scans the source for directive
  blocks post-parse (it already post-processes `{.attrs}`) and emits directive
  tokens in tree order;
- the **markdown-it** adapter enables a container plugin and normalizes the
  plugin's tokens to the same shape;
- the Python segmenter, builders, MJML nodes and linter consume only the
  normalized tokens; they never see a parser-specific directive representation.

### Token contract

Directives produce **atomic** tokens (`nesting = 0`, `tag = ""`, `info = ""`)
that carry their nested content in `children`, not open/close pairs.

| Directive | `type` | `nesting` | `attrs` | `children` |
|---|---|---|---|---|
| `spacer` | `spacer` | `0` | optional `height` | `[]` |
| `columns` | `columns` | `0` | optional `gap` | `column` tokens, in source order |
| `column` | `column` | `0` | optional `width` | the normal block tokens parsed from the column body |

Rules:

- `spacer`, `columns` and `column` tokens are self-closing (`nesting = 0`).
- `line` and `column` are 1-based and point at the opening directive line, at
  the first `:` of the marker. Directives start at column 1 (no leading
  indentation), so the directive tokens report `column = 1`.
- `content` is empty for all three directive tokens.
- `attrs` contains a key only when the author wrote it; the parser does not
  inject defaults. Defaults are applied downstream by the builders:
  `spacer` height `24px`, `columns` gap `16px`, `column` width auto.
- `columns.children` contains only `column` tokens. `column.children` contains
  the same block tokens the normal parser would produce for the body, with
  their original 1-based source positions preserved.
- Inline children of a `column` body keep the parser's usual inline shape
  (`paragraph_open` / `inline` / `paragraph_close`, `heading_*`, list tokens,
  `fence`, `table_*`, ...).

### Attribute syntax

Attributes follow the directive name on the opening line:

```markdown
::: spacer height="32px"
:::

::: columns gap="24px"
::: column width="50%"
Contenido.
:::
:::
```

- Opener: `:::` then at least one space, the directive name, then zero or more
  whitespace-separated `key=value` pairs, then optional trailing whitespace.
- Value: a double-quoted or single-quoted string (matching quotes are stripped),
  or a bare token without whitespace. Quoted values are recommended and are
  required when the value contains spaces.
- Recognized keys: `height` for `spacer`, `gap` for `columns`, `width` for
  `column`. Unknown keys are ignored; only recognized keys reach `attrs`.
- Closer: a line containing only `:::` and optional surrounding whitespace.

### Recognition scope

- Directives are recognized only at the **document top level** (column 1).
- Inside a `columns` body, `::: column` openers are recognized as cell
  delimiters.
- Inside a `column` body, every block construct is parsed normally, but `:::`
  directives are **not** recognized again. Nested containers are out of scope.
- A `columns` that contains anything other than whitespace and `column`
  directives (including a nested `::: columns` outside a cell) is malformed and
  falls back literally.

### Safety and fallback

- `:::` inside a fenced code block (``` or ~~~) is ignored; the fence content is
  preserved byte-for-byte and no directive tokens are produced.
- Malformed, unclosed or unknown containers remain **literal Markdown**: the
  parser does not raise, does not drop content and does not guess. The lines
  flow through the normal block parser as text/paragraphs.
- Unknown directive names, a top-level `::: column` without `columns`, an
  unclosed `spacer`/`columns`/`column`, a `spacer` with a non-whitespace body,
  and a stray `:::` are all literal fallbacks.

### Authoritative source and defaults

`docs/email-structure.md` is the authoritative syntax reference. Defaults:

- `spacer` height: `24px`
- `columns` gap: `16px`
- `column` width: auto

## Consequences

Positive:

- `::: spacer`, `::: columns` and `::: column` produce real `Spacer` and
  `Columns` elements with both the comrak and markdown-it parsers.
- One normalized token contract keeps the segmenter, builders, MJML renderer and
  linter parser-agnostic.
- The documented syntax and the rendered output finally agree, so the playground
  samples and user templates stop showing literal `:::`.
- Directive tokens are atomic, which is simpler for builders than open/close
  pairs and avoids leaking a new nesting protocol into the segmenter.
- Fence-safe scanning means code examples that teach the syntax do not become
  live containers.

Negative / trade-offs:

- The comrak crate changes, so the compiled wheel must be rebuilt and every
  platform in the wheel matrix revalidated.
- Both parsers need directive tests plus a parity test; a construct dropped by
  one parser is a bug, exactly as the GFM parity contract states.
- The segmenter's `build_columns` must actually consume `column.children`, the
  MJML `Columns` node must render real child elements instead of dataclass
  representations, and the linter must recurse into column children. Those are
  separate activities, but they become mandatory once tokens exist.
- Nested containers are deliberately out of scope; the fallback is literal, not
  a best-effort tree.

## Alternatives considered

- **Python preprocessor before the parser.** Strip `:::` blocks in Python,
  parse each body with whichever parser is selected, then splice tokens. This
  avoids touching the wheel but re-implements source offsets in Python, needs a
  second parse per cell, and risks diverging from the parser's position and
  fence semantics. It also runs before the parser, so it cannot be made
  fence-safe without duplicating CommonMark fence rules. Rejected because it
  trades a real parser feature for fragile string surgery.
- **Documentation-only change.** Remove `spacer`/`columns` from the docs and
  keep the builders unreachable. Rejected: the elements are already
  implemented, the story value is real rendering, and the playground needs a
  genuine multi-column sample.
- **A generic `container_open`/`container_close` token pair.** Rejected: it
  introduces a new nesting protocol that every builder and the linter must
  understand. Atomic tokens with typed children are smaller and map directly to
  the existing `Columns`/`ColumnCell` models.
- **Support nested containers now.** Rejected for this story: nesting a
  `columns` inside a `column` multiplies the layout and fallback cases and is
  not needed by any documented example. Literal fallback keeps behavior
  predictable.

## Links

- Story: `US-021` — Renderizar contenedores personalizados (spacer/columns) y
  alinear lenguajes documentados.
- Related: ADR-010 (GenericToken), ADR-011 (comrak/PyO3 parser),
  ADR-012 (inline HTML model).
- Syntax reference: `docs/email-structure.md`.
- Contract and executable test matrix: `docs/planning/contracts.md`.
