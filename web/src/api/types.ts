/**
 * Types shared between the live render client and its consumers.
 *
 * These mirror the `POST /render` contract documented in
 * `docs/planning/contracts.md`. The server always sends `html`; the remaining
 * fields default to empty values when absent.
 */

/** A lint or highlighting finding returned by the render API. */
export interface RenderWarning {
  /** One-based source line. */
  line: number;
  /** One-based source column. */
  column: number;
  /** Stable rule code such as `LINK_RELATIVE_URL`. */
  code: string;
  /** Human-readable description. */
  message: string;
  /** Suggested fix. */
  suggestion: string;
  /** `error`, `warning` or `info`. */
  severity: string;
}

/** Successful result of a live render request. */
export interface RenderResult {
  /** Email-safe HTML document; always present. */
  html: string;
  /** Plain-text value from `markdown_to_email`; empty when absent. */
  text: string;
  /** Resolved theme mapping; empty when absent. */
  meta: Record<string, unknown>;
  /** Lint and highlighting findings; empty when absent. */
  warnings: RenderWarning[];
}

/** Categories of failure surfaced by {@link renderMarkdown}. */
export type RenderErrorKind =
  | "http"
  | "network"
  | "timeout"
  | "aborted"
  | "invalid";

/** Minimal `fetch` signature so callers can inject a test double. */
export type FetchLike = (
  input: RequestInfo | URL,
  init?: RequestInit,
) => Promise<Response>;
