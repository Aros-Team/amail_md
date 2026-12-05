/**
 * Browser client for the `playrun` render API.
 *
 * The playground can render Markdown live against a user-deployed service.
 * This module owns the request, the timeout/abort behaviour and the typed error
 * model; UI code only decides what to do with the result or the failure.
 */

import type {
  FetchLike,
  RenderErrorKind,
  RenderResult,
  RenderWarning,
} from "./types";

/** Default request timeout in milliseconds. */
export const DEFAULT_TIMEOUT_MS = 20_000;

/** Options accepted by {@link RenderError}. */
export interface RenderErrorOptions {
  /** HTTP status for an `http` failure. */
  status?: number;
  /** Human-readable server detail, when present. */
  detail?: string;
}

/**
 * Typed failure raised by {@link renderMarkdown}.
 *
 * `kind` tells the caller whether to fall back to fixtures (`network`,
 * `timeout`, `aborted`, `invalid`) or surface a request error (`http`).
 */
export class RenderError extends Error {
  /** Failure category. */
  readonly kind: RenderErrorKind;
  /** HTTP status for an `http` failure. */
  readonly status?: number;
  /** Server detail text for an `http` failure. */
  readonly detail?: string;

  /**
   * Create a render failure.
   *
   * @param kind - Failure category.
   * @param message - Human-readable message.
   * @param options - Optional HTTP status and server detail.
   */
  constructor(
    kind: RenderErrorKind,
    message: string,
    options: RenderErrorOptions = {},
  ) {
    super(message);
    this.name = "RenderError";
    this.kind = kind;
    this.status = options.status;
    this.detail = options.detail;
  }
}

/** Options accepted by {@link renderMarkdown}. */
export interface RenderOptions {
  /** Absolute API base URL; trailing slashes are trimmed. */
  baseUrl: string;
  /** Fetch implementation, defaulting to the global `fetch`. */
  fetchImpl?: FetchLike;
  /** Request timeout in milliseconds; defaults to {@link DEFAULT_TIMEOUT_MS}. */
  timeoutMs?: number;
  /** Caller signal combined with the internal timeout controller. */
  signal?: AbortSignal;
}

/**
 * Normalize the configured API base URL.
 *
 * @param value - Raw environment value.
 * @returns The trimmed URL without trailing slashes, or `null` when blank.
 */
export function apiBaseFromEnv(
  value: string | null | undefined,
): string | null {
  if (value === null || value === undefined) {
    return null;
  }

  const trimmed = value.trim().replace(/\/+$/, "");
  return trimmed === "" ? null : trimmed;
}

/**
 * Report whether live rendering is configured.
 *
 * @param value - API base URL; defaults to `VITE_PLAYGROUND_API_BASE`.
 * @returns `true` when a non-empty base URL is configured.
 */
export function isLiveConfigured(
  value: string | null | undefined = import.meta.env
    .VITE_PLAYGROUND_API_BASE,
): boolean {
  return apiBaseFromEnv(value) !== null;
}

/**
 * Render one Markdown document against the live API.
 *
 * @param markdown - Markdown source to render.
 * @param options - Endpoint, optional fetch implementation, timeout and signal.
 * @returns The typed render result.
 * @throws {RenderError} With a `kind` describing the failure.
 */
export async function renderMarkdown(
  markdown: string,
  options: RenderOptions,
): Promise<RenderResult> {
  const base = apiBaseFromEnv(options.baseUrl);
  if (base === null) {
    throw new RenderError(
      "invalid",
      "The render API base URL is not configured.",
    );
  }

  const fetchImpl: FetchLike = options.fetchImpl ?? fetch;
  const timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS;
  const controller = new AbortController();
  let timedOut = false;

  const timer = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, timeoutMs);

  const externalSignal = options.signal;
  const onExternalAbort = () => controller.abort();
  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort();
    } else {
      externalSignal.addEventListener("abort", onExternalAbort, { once: true });
    }
  }

  try {
    const response = await fetchImpl(`${base}/render`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ markdown }),
      signal: controller.signal,
    });

    if (!response.ok) {
      const detail = await readErrorDetail(response);
      throw new RenderError(
        "http",
        detail ?? `Render request failed with status ${response.status}.`,
        { status: response.status, detail },
      );
    }

    let payload: unknown;
    try {
      payload = await response.json();
    } catch {
      throw new RenderError(
        "invalid",
        "The render API returned a body that is not valid JSON.",
      );
    }

    return parseRenderResult(payload);
  } catch (error) {
    if (error instanceof RenderError) {
      throw error;
    }
    if (isAbortError(error)) {
      if (timedOut) {
        throw new RenderError(
          "timeout",
          `The render request timed out after ${timeoutMs} ms.`,
        );
      }
      throw new RenderError("aborted", "The render request was aborted.");
    }
    throw new RenderError("network", "The render API could not be reached.");
  } finally {
    clearTimeout(timer);
    externalSignal?.removeEventListener("abort", onExternalAbort);
  }
}

/** Return true when a value is a non-null object. */
function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

/** Return true when an error looks like an `AbortError`. */
function isAbortError(error: unknown): boolean {
  return isRecord(error) && error["name"] === "AbortError";
}

/** Return true when a value matches the {@link RenderWarning} shape. */
function isRenderWarning(value: unknown): value is RenderWarning {
  return (
    isRecord(value) &&
    typeof value["line"] === "number" &&
    typeof value["column"] === "number" &&
    typeof value["code"] === "string" &&
    typeof value["message"] === "string" &&
    typeof value["suggestion"] === "string" &&
    typeof value["severity"] === "string"
  );
}

/**
 * Extract the human-readable detail from a FastAPI error response.
 *
 * @param response - Non-2xx response.
 * @returns The joined detail text, or `undefined` when none is present.
 */
async function readErrorDetail(response: Response): Promise<string | undefined> {
  try {
    const body: unknown = await response.json();
    if (!isRecord(body) || !("detail" in body)) {
      return undefined;
    }
    const detail = body["detail"];
    if (typeof detail === "string") {
      return detail;
    }
    if (Array.isArray(detail)) {
      const messages = detail.map((item) =>
        isRecord(item) && typeof item["msg"] === "string"
          ? item["msg"]
          : String(item),
      );
      return messages.length > 0 ? messages.join("; ") : undefined;
    }
  } catch {
    return undefined;
  }
  return undefined;
}

/**
 * Validate and normalize a successful response payload.
 *
 * @param payload - Parsed JSON body.
 * @returns The typed render result.
 * @throws {RenderError} When `html` is missing or not a string.
 */
function parseRenderResult(payload: unknown): RenderResult {
  if (!isRecord(payload) || typeof payload["html"] !== "string") {
    throw new RenderError(
      "invalid",
      "The render API response is missing a string html field.",
    );
  }

  return {
    html: payload["html"],
    text: typeof payload["text"] === "string" ? payload["text"] : "",
    meta: isRecord(payload["meta"]) ? payload["meta"] : {},
    warnings: Array.isArray(payload["warnings"])
      ? payload["warnings"].filter(isRenderWarning)
      : [],
  };
}
