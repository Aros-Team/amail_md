/**
 * Live-render wiring for the playground shell.
 *
 * The playground component never imports the API client. This module is the
 * boundary: it turns `VITE_PLAYGROUND_API_BASE` into a {@link RenderHandler},
 * or returns `undefined` when the site is built for fixture-only rendering.
 */

import { apiBaseFromEnv, renderMarkdown } from "../api/client";
import type { FetchLike } from "../api/types";
import type { RenderHandler } from "../playground/playground";

/** Options used to build a live handler, mainly for tests. */
export interface LiveRenderOptions {
  /** Fetch implementation; defaults to the global `fetch`. */
  fetchImpl?: FetchLike;
  /** Request timeout in milliseconds; defaults to the client value. */
  timeoutMs?: number;
}

/**
 * Create the `onRender` handler from a configured API base.
 *
 * Empty, whitespace-only and `null` values disable live rendering so the
 * playground keeps the generated fixtures. A configured value is normalized
 * with {@link apiBaseFromEnv} and every render is delegated to
 * {@link renderMarkdown}, which owns the request, timeout and typed errors.
 *
 * @param base - Raw `VITE_PLAYGROUND_API_BASE` value.
 * @param options - Optional fetch implementation and timeout for tests.
 * @returns A render handler, or `undefined` when no API is configured.
 */
export function createLiveRenderHandler(
  base: string | null | undefined,
  options: LiveRenderOptions = {},
): RenderHandler | undefined {
  const baseUrl = apiBaseFromEnv(base);
  if (baseUrl === null) {
    return undefined;
  }

  return (markdown, signal) =>
    renderMarkdown(markdown, {
      baseUrl,
      fetchImpl: options.fetchImpl,
      timeoutMs: options.timeoutMs,
      signal,
    });
}
