/**
 * Pure playground state and reducers.
 *
 * The UI is a thin renderer over this module: every transition returns a new
 * immutable state object, which keeps the editor, preview, tabs and status bar
 * in sync without a framework. Nothing here touches the DOM.
 */

import type { Sample, SampleWarning } from "../data/samples";

/** Tabs available in the editor pane. */
export type Tab = "markdown" | "html" | "text";

/** Preview widths offered by the toolbar. */
export type Device = "desktop" | "mobile";

/**
 * Render lifecycle shown in the status bar.
 *
 * `reference` means the fixture is on screen; `ready` means the last live
 * render succeeded.
 */
export type RenderStatus = "reference" | "rendering" | "ready" | "error";

/** Everything the playground renderers need to draw the workspace. */
export interface PlaygroundState {
  /** Id of the selected curated sample. */
  readonly sampleId: string;
  /** Markdown source of the selected sample, used for dirty tracking. */
  readonly baselineMarkdown: string;
  /** Current editor content. */
  readonly markdown: string;
  /** Active editor tab. */
  readonly activeTab: Tab;
  /** Preview width. */
  readonly device: Device;
  /** Current render lifecycle state. */
  readonly status: RenderStatus;
  /** `true` when the editor differs from the sample baseline. */
  readonly dirty: boolean;
  /** HTML currently shown in the preview. */
  readonly html: string;
  /** Plain-text value shown in the Text tab. */
  readonly text: string;
  /** Warnings from the fixture or the last live render. */
  readonly warnings: readonly SampleWarning[];
  /** Duration of the last successful live render in ms, or `null`. */
  readonly durationMs: number | null;
  /** Human-readable failure from the last render, or `null`. */
  readonly error: string | null;
}

/** Result fields accepted by {@link renderSucceeded}. */
export interface RenderOutcome {
  /** Email-safe HTML to preview. */
  html: string;
  /** Plain-text value for the Text tab. */
  text: string;
  /** Findings reported by the renderer. */
  warnings: readonly SampleWarning[];
}

/**
 * Build the initial state for a selected sample.
 *
 * @param sample - Curated sample used for the first paint.
 * @returns A pristine state showing the fixture in reference mode.
 */
export function createInitialState(sample: Sample): PlaygroundState {
  return {
    sampleId: sample.id,
    baselineMarkdown: sample.markdown,
    markdown: sample.markdown,
    activeTab: "markdown",
    device: "desktop",
    status: "reference",
    dirty: false,
    html: sample.html,
    text: sample.text,
    warnings: sample.warnings,
    durationMs: null,
    error: null,
  };
}

/**
 * Replace the selected sample and reset its dependent state.
 *
 * The active tab returns to Markdown and the dirty flag clears; the chosen
 * preview device is preserved.
 *
 * @param state - Current state.
 * @param sample - Sample to select.
 * @returns A fresh state for the new sample.
 */
export function selectSample(
  state: PlaygroundState,
  sample: Sample,
): PlaygroundState {
  return { ...createInitialState(sample), device: state.device };
}

/**
 * Update the editor content and recompute dirty tracking.
 *
 * @param state - Current state.
 * @param markdown - New Markdown source.
 * @returns State with the new source and dirty flag.
 */
export function setMarkdown(
  state: PlaygroundState,
  markdown: string,
): PlaygroundState {
  return { ...state, markdown, dirty: markdown !== state.baselineMarkdown };
}

/**
 * Select an explicit output tab.
 *
 * @param state - Current state.
 * @param tab - Tab to activate.
 * @returns State with the requested tab.
 */
export function setTab(state: PlaygroundState, tab: Tab): PlaygroundState {
  return { ...state, activeTab: tab };
}

/**
 * Select an explicit preview width.
 *
 * @param state - Current state.
 * @param device - Device to activate.
 * @returns State with the requested device.
 */
export function setDevice(
  state: PlaygroundState,
  device: Device,
): PlaygroundState {
  return { ...state, device };
}

/**
 * Toggle between desktop and mobile preview widths.
 *
 * @param state - Current state.
 * @returns State with the opposite device.
 */
export function toggleDevice(state: PlaygroundState): PlaygroundState {
  return setDevice(state, state.device === "desktop" ? "mobile" : "desktop");
}

/**
 * Enter the rendering state before a live request starts.
 *
 * @param state - Current state.
 * @returns State with `rendering` status and any previous error cleared.
 */
export function beginRender(state: PlaygroundState): PlaygroundState {
  return { ...state, status: "rendering", error: null };
}

/**
 * Apply a successful live render.
 *
 * @param state - Current state.
 * @param result - HTML, text and warnings returned by the handler.
 * @param durationMs - Wall-clock duration of the request.
 * @returns State in `ready` status with the new output.
 */
export function renderSucceeded(
  state: PlaygroundState,
  result: RenderOutcome,
  durationMs: number,
): PlaygroundState {
  return {
    ...state,
    status: "ready",
    html: result.html,
    text: result.text,
    warnings: result.warnings,
    durationMs,
    error: null,
  };
}

/**
 * Record a failed live render while keeping the last output visible.
 *
 * @param state - Current state.
 * @param message - Human-readable failure.
 * @returns State in `error` status.
 */
export function renderFailed(
  state: PlaygroundState,
  message: string,
): PlaygroundState {
  return { ...state, status: "error", error: message };
}

/**
 * Return the label shown in the status bar.
 *
 * @param state - Current state.
 * @returns A human-readable status message.
 */
export function statusLabel(state: PlaygroundState): string {
  if (state.status === "ready" && state.markdown.trim() === "") {
    return "Nothing to render";
  }
  if (state.status === "rendering") {
    return "Rendering…";
  }
  if (state.status === "ready") {
    const base = `Rendered in ${state.durationMs ?? 0} ms`;
    const count = state.warnings.length;
    return count === 0 ? base : `${base} · ${count} ${plural(count, "warning")}`;
  }
  if (state.status === "error") {
    return "Render failed. Showing reference output.";
  }
  return "Reference output";
}

/**
 * Count logical lines in a text value.
 *
 * @param text - Text to measure.
 * @returns `0` for empty text, otherwise the newline-separated line count.
 */
export function lineCount(text: string): number {
  return text === "" ? 0 : text.split(/\r\n|\r|\n/).length;
}

/**
 * Format a line count for the status bar.
 *
 * @param text - Text to measure.
 * @returns A singular or plural label such as `"3 lines"`.
 */
export function formatLines(text: string): string {
  const count = lineCount(text);
  return `${count} ${plural(count, "line")}`;
}

/**
 * Format a byte count with at most one decimal place.
 *
 * @param bytes - UTF-8 size in bytes.
 * @returns A compact label such as `"1.5 KB"`.
 */
export function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes <= 0) {
    return "0 B";
  }
  if (bytes < 1024) {
    return `${Math.round(bytes)} B`;
  }
  const kilobytes = bytes / 1024;
  if (kilobytes < 1024) {
    return `${roundUnit(kilobytes)} KB`;
  }
  return `${roundUnit(kilobytes / 1024)} MB`;
}

/** Append an `s` unless the count is exactly one. */
function plural(count: number, noun: string): string {
  return count === 1 ? noun : `${noun}s`;
}

/** Show one decimal below ten and round above it. */
function roundUnit(value: number): string {
  return value < 10 ? value.toFixed(1) : String(Math.round(value));
}
