/**
 * Playground composition root.
 *
 * Builds the toolbar, editor, sandboxed preview and status bar, and wires them
 * to the pure reducers in `state.ts`. Live rendering is injected through
 * {@link RenderHandler}, so this module never imports the API client and can be
 * mounted with fixtures alone.
 */

import type { Sample, SampleWarning } from "../data/samples";
import type { RenderResult } from "../api/types";
import "../styles/playground.css";
import { createEditor } from "./editor";
import { createPreview } from "./preview";
import {
  beginRender,
  createInitialState,
  formatBytes,
  formatLines,
  renderFailed,
  renderSucceeded,
  selectSample,
  setDevice,
  setMarkdown,
  setTab,
  statusLabel,
  type Device,
  type PlaygroundState,
  type Tab,
} from "./state";
import { createToolbar } from "./toolbar";

export type { RenderResult } from "../api/types";

/**
 * Live render boundary supplied by the host application.
 *
 * @param markdown - Current editor source.
 * @param signal - Aborted when a newer render starts or the workspace unmounts.
 * @returns HTML, text and warnings for the preview.
 */
export type RenderHandler = (
  markdown: string,
  signal: AbortSignal,
) => Promise<RenderResult>;

/** Options accepted by {@link mountPlayground}. */
export interface PlaygroundOptions {
  /** Curated samples shown in the selector, in fixture order. */
  samples: readonly Sample[];
  /** Optional live renderer; fixtures are kept when omitted. */
  onRender?: RenderHandler;
}

/** Public control surface returned by {@link mountPlayground}. */
export interface PlaygroundApi {
  /** Read the current immutable state. */
  getState(): PlaygroundState;
  /** Select a sample by id, falling back to the first sample. */
  setSample(id: string): void;
  /** Replace the editor source and update dirty tracking. */
  setMarkdown(markdown: string): void;
}

/** Preferred first-paint sample id, matching the fixture default. */
const PREFERRED_SAMPLE_ID = "newsletter";

/**
 * Mount the playground workspace inside a container.
 *
 * The container's existing content is replaced. The returned API exposes the
 * state and the two programmatic controls ACT-05 needs.
 *
 * @param container - Element that becomes the workspace root.
 * @param options - Curated samples and an optional render handler.
 * @returns The playground control surface.
 */
export function mountPlayground(
  container: HTMLElement,
  options: PlaygroundOptions,
): PlaygroundApi {
  const initialSample = resolveInitialSample(options.samples);

  container.classList.add("pg");
  container.replaceChildren();

  let state = createInitialState(initialSample);
  let controller: AbortController | null = null;

  const toolbar = createToolbar({
    samples: options.samples,
    initialSampleId: state.sampleId,
    initialDevice: state.device,
    onSelectSample: (id) => {
      selectSampleById(id);
    },
    onDeviceChange: (device) => {
      applyDevice(device);
    },
    onRender: () => {
      void handleRender();
    },
    onCopy: () => {
      void handleCopy();
    },
    onDownload: () => {
      handleDownload();
    },
  });

  const editor = createEditor({
    value: state.markdown,
    filename: filenameFor(state),
    onInput: (value) => {
      state = setMarkdown(state, value);
      syncStatus();
    },
    onRender: () => {
      void handleRender();
    },
    onTabChange: (tab) => {
      state = setTab(state, tab);
      editor.setFilename(filenameFor(state));
      syncStatus();
    },
  });

  const preview = createPreview();

  const workspace = document.createElement("div");
  workspace.className = "pg-workspace";
  workspace.append(editor.element, preview.element);

  const warnings = document.createElement("ul");
  warnings.className = "pg-warnings";
  warnings.setAttribute("aria-label", "Render warnings");
  warnings.hidden = true;

  const status = document.createElement("div");
  status.className = "pg-status";
  status.innerHTML = `
    <span class="pg-status__meta"></span>
    <span class="pg-status__message" role="status" aria-live="polite">
      <span class="pg-status__dot" aria-hidden="true"></span>
      <span class="pg-status__text"></span>
    </span>`;

  const meta = requireElement<HTMLElement>(status, ".pg-status__meta");
  const statusText = requireElement<HTMLElement>(status, ".pg-status__text");

  const note = document.createElement("span");
  note.className = "sr-only";
  note.setAttribute("role", "status");
  note.setAttribute("aria-live", "polite");

  container.append(toolbar.element, workspace, warnings, status, note);

  /** Map a state tab to its file extension. */
  function extensionFor(tab: Tab): string {
    if (tab === "markdown") {
      return "md";
    }
    return tab === "html" ? "html" : "txt";
  }

  /** Build the filename shown in the editor and used for downloads. */
  function filenameFor(current: PlaygroundState): string {
    return `${current.sampleId}.${extensionFor(current.activeTab)}`;
  }

  /** Return the content of the active tab. */
  function activeContent(): string {
    if (state.activeTab === "html") {
      return state.html;
    }
    return state.activeTab === "text" ? state.text : state.markdown;
  }

  /** Update the status bar from the current state. */
  function syncStatus(): void {
    container.dataset["status"] = state.status;
    const size = new TextEncoder().encode(state.markdown).length;
    const dirty = state.dirty ? " · Modified" : "";
    meta.textContent = `${formatLines(state.markdown)} · ${formatBytes(size)}${dirty}`;
    statusText.textContent = statusLabel(state);
  }

  /** Update the warning list from the current state and last error. */
  function syncWarnings(): void {
    warnings.replaceChildren();

    const items: Array<{ code: string; message: string }> = state.warnings.map(
      (warning: SampleWarning) => ({
        code: warning.code,
        message: warning.message,
      }),
    );
    if (state.error) {
      items.unshift({ code: "ERROR", message: state.error });
    }

    if (items.length === 0) {
      warnings.hidden = true;
      return;
    }

    for (const item of items) {
      const entry = document.createElement("li");
      entry.className = "pg-warning";
      const code = document.createElement("span");
      code.className = "pg-warning__code";
      code.textContent = item.code;
      const message = document.createElement("span");
      message.className = "pg-warning__message";
      message.textContent = item.message;
      entry.append(code, message);
      warnings.append(entry);
    }
    warnings.hidden = false;
  }

  /** Push HTML and text output into the editor tabs and preview. */
  function syncOutput(): void {
    editor.setOutput("html", state.html);
    editor.setOutput("text", state.text);
    preview.setHtml(state.html);
  }

  /** Announce a short action result to screen readers. */
  function announce(message: string): void {
    note.textContent = message;
  }

  /** Select a sample and repaint everything derived from it. */
  function selectSampleById(id: string): void {
    const sample =
      options.samples.find((candidate) => candidate.id === id) ??
      options.samples[0];
    if (!sample) {
      return;
    }

    state = selectSample(state, sample);
    toolbar.setSampleId(state.sampleId);
    editor.setValue(state.markdown);
    editor.setFilename(filenameFor(state));
    editor.setTab(state.activeTab);
    syncOutput();
    syncStatus();
    syncWarnings();
  }

  /** Apply a preview width everywhere it is reflected. */
  function applyDevice(device: Device): void {
    state = setDevice(state, device);
    toolbar.setDevice(device);
    preview.setDevice(device);
  }

  /** Render the current Markdown through the injected handler. */
  async function handleRender(): Promise<void> {
    if (!options.onRender) {
      state = { ...state, status: "reference", durationMs: null, error: null };
      preview.setHtml(state.html);
      syncStatus();
      syncWarnings();
      return;
    }

    controller?.abort();
    const current = new AbortController();
    controller = current;

    state = beginRender(state);
    toolbar.setBusy(true);
    syncStatus();
    syncWarnings();

    const started = performance.now();
    try {
      const result = await options.onRender(state.markdown, current.signal);
      if (current.signal.aborted) {
        return;
      }
      const duration = Math.max(0, Math.round(performance.now() - started));
      state = renderSucceeded(state, result, duration);
      syncOutput();
      syncStatus();
      syncWarnings();
    } catch (error) {
      if (current.signal.aborted) {
        return;
      }
      const message =
        error instanceof Error ? error.message : "The render request failed.";
      state = renderFailed(state, message);
      syncStatus();
      syncWarnings();
    } finally {
      if (controller === current) {
        controller = null;
        toolbar.setBusy(false);
      }
    }
  }

  /** Copy the active tab to the clipboard. */
  async function handleCopy(): Promise<void> {
    try {
      if (!navigator.clipboard) {
        throw new Error("Clipboard API unavailable");
      }
      await navigator.clipboard.writeText(activeContent());
      announce(`Copied ${filenameFor(state)}.`);
    } catch {
      announce("Copy failed. Select the text and copy manually.");
    }
  }

  /** Download the active tab as a file. */
  function handleDownload(): void {
    const filename = filenameFor(state);
    const type =
      state.activeTab === "html"
        ? "text/html;charset=utf-8"
        : "text/plain;charset=utf-8";
    const blob = new Blob([activeContent()], { type });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.append(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    announce(`Downloaded ${filename}.`);
  }

  editor.setValue(state.markdown);
  editor.setFilename(filenameFor(state));
  editor.setTab("markdown");
  syncOutput();
  preview.setDevice(state.device);
  toolbar.setDevice(state.device);
  syncStatus();
  syncWarnings();

  return {
    getState: () => state,
    setSample: (id: string) => {
      selectSampleById(id);
    },
    setMarkdown: (markdown: string) => {
      state = setMarkdown(state, markdown);
      editor.setValue(markdown);
      syncStatus();
    },
  };
}

/**
 * Resolve the first-paint sample.
 *
 * @param samples - Curated samples from the fixture.
 * @returns The preferred sample when present, otherwise the first one.
 * @throws {Error} When no samples are available.
 */
function resolveInitialSample(samples: readonly Sample[]): Sample {
  const preferred =
    samples.find((sample) => sample.id === PREFERRED_SAMPLE_ID) ?? samples[0];
  if (!preferred) {
    throw new Error("mountPlayground requires at least one sample");
  }
  return preferred;
}

/**
 * Find a required descendant or fail loudly during development.
 *
 * @param root - Element to search.
 * @param selector - CSS selector for the required element.
 * @returns The matching element, typed by the caller.
 */
function requireElement<T extends Element>(root: ParentNode, selector: string): T {
  const element = root.querySelector<T>(selector);
  if (!element) {
    throw new Error(`Playground element not found: ${selector}`);
  }
  return element;
}
