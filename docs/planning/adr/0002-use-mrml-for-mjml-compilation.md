# ADR 0002 — Use MRML for MJML compilation

- Status: accepted (reconstructed from code on 2026-04-04)
- Date: 2026-04-04 (reconstructed)

## Context

The project needs to produce email-safe HTML from Markdown. MJML is a common
email layout language, but the reference MJML toolchain is Node.js-based.

## Decision

Use `mrml` (Rust-backed Python binding) to compile MJML to HTML. The internal
pipeline renders typed elements to MJML fragments and passes a composed MJML
document to `mrml.to_html()`.

## Consequences

- No Node.js runtime required for core rendering.
- HTML safety/compatibility relies on MJML/MRML semantics.
- The MJML string is an internal intermediate; the public contract is HTML.
- Any MJML feature limitation is bounded by the `mrml` version in use.
