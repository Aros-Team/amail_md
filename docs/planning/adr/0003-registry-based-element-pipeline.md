# ADR 0003 — Registry-based element pipeline

- Status: accepted (reconstructed from code on 2026-04-04)
- Date: 2026-04-04 (reconstructed)

## Context

The converter supports multiple Markdown/email elements (heading, paragraph,
link, image, button, list, quote, code, table, divider, spacer, columns).
Each element needs parsing/segmentation behavior and MJML rendering behavior.

## Decision

Use explicit registries to map element types/tokens to builders and renderers:

- Segmenter registry maps parsed token structures to `EmailStructure` builders.
- MJML registry maps `EmailStructure` model types to MJML node renderers.
- The orchestrator and compiler look up handlers in registries; missing handlers
  fail loudly.

## Consequences

- Adding an element is a local, repeatable change (model + builder + node +
  registry wiring + tests).
- Core pipeline remains generic; element-specific logic lives in
  builders/renderers.
- Registry completeness is important; missing registration surfaces as runtime
  `NotImplementedError` (and should be covered by tests).
