/**
 * Playground toolbar: sample selector, device segmented control and actions.
 *
 * The toolbar is a dumb renderer: it forwards user intent to the callbacks
 * provided by {@link mountPlayground} and exposes setters for external state
 * changes. It owns no rendering or request logic.
 */

import type { Sample } from "../data/samples";
import type { Device } from "./state";

/** Options accepted by {@link createToolbar}. */
export interface ToolbarOptions {
  /** Curated samples shown in the selector, in fixture order. */
  samples: readonly Sample[];
  /** Sample selected on first paint. */
  initialSampleId: string;
  /** Initial preview device. */
  initialDevice: Device;
  /** Called when the user picks a sample. */
  onSelectSample: (id: string) => void;
  /** Called when the user switches the preview width. */
  onDeviceChange: (device: Device) => void;
  /** Called when the user activates Render. */
  onRender: () => void;
  /** Called when the user copies the active tab. */
  onCopy: () => void;
  /** Called when the user downloads the active tab. */
  onDownload: () => void;
}

/** Imperative handle returned by {@link createToolbar}. */
export interface ToolbarHandle {
  /** Toolbar element to append above the workspace. */
  element: HTMLElement;
  /** Reflect the in-flight render state on the Render button. */
  setBusy(busy: boolean): void;
  /** Reflect the selected preview device. */
  setDevice(device: Device): void;
  /** Reflect the selected sample without firing `onSelectSample`. */
  setSampleId(id: string): void;
}

const COPY_ICON = `
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none"
       stroke="currentColor" stroke-width="1.8" stroke-linecap="round"
       stroke-linejoin="round" aria-hidden="true">
    <rect x="9" y="9" width="12" height="12" rx="2" />
    <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
  </svg>`;

const DOWNLOAD_ICON = `
  <svg width="16" height="16" viewBox="0 0 24 24" fill="none"
       stroke="currentColor" stroke-width="1.8" stroke-linecap="round"
       stroke-linejoin="round" aria-hidden="true">
    <path d="M12 3v12" />
    <path d="m7 10 5 5 5-5" />
    <path d="M5 21h14" />
  </svg>`;

const RENDER_ICON = `
  <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor"
       aria-hidden="true">
    <path d="M8 5v14l11-7z" />
  </svg>`;

/**
 * Create the toolbar.
 *
 * @param options - Samples, initial values and action callbacks.
 * @returns A handle exposing the element and reflective setters.
 */
export function createToolbar(options: ToolbarOptions): ToolbarHandle {
  const element = document.createElement("div");
  element.className = "pg-toolbar";
  element.setAttribute("role", "toolbar");
  element.setAttribute("aria-label", "Playground controls");
  element.innerHTML = `
    <label class="pg-field">
      <span class="sr-only">Sample</span>
      <select class="pg-select" aria-label="Sample">
        ${options.samples
          .map(
            (sample) =>
              `<option value="${escapeAttribute(sample.id)}">` +
              `${escapeText(sample.label)}</option>`,
          )
          .join("")}
      </select>
    </label>

    <div class="pg-segmented" role="group" aria-label="Preview width">
      <button class="pg-segment" type="button" data-device="desktop">Desktop</button>
      <button class="pg-segment" type="button" data-device="mobile">Mobile</button>
    </div>

    <div class="pg-toolbar__actions">
      <button class="pg-icon-button" type="button" data-action="copy"
              aria-label="Copy active tab" title="Copy active tab">
        ${COPY_ICON}
      </button>
      <button class="pg-icon-button" type="button" data-action="download"
              aria-label="Download active tab" title="Download active tab">
        ${DOWNLOAD_ICON}
      </button>
      <button class="pg-button pg-button--solid pg-render" type="button"
              data-action="render" title="Render (Ctrl or Cmd + Enter)">
        ${RENDER_ICON}
        <span class="pg-render__label">Render</span>
        <kbd class="pg-render__kbd" aria-hidden="true">Ctrl/&#8984; &#9166;</kbd>
      </button>
    </div>`;

  const select = requireElement<HTMLSelectElement>(element, ".pg-select");
  const segments = Array.from(
    element.querySelectorAll<HTMLButtonElement>(".pg-segment"),
  );
  const renderButton = requireElement<HTMLButtonElement>(
    element,
    "[data-action='render']",
  );
  const renderLabel = requireElement<HTMLElement>(
    renderButton,
    ".pg-render__label",
  );
  const copyButton = requireElement<HTMLButtonElement>(
    element,
    "[data-action='copy']",
  );
  const downloadButton = requireElement<HTMLButtonElement>(
    element,
    "[data-action='download']",
  );

  let busy = false;

  const applyDevice = (device: Device): void => {
    for (const button of segments) {
      button.setAttribute(
        "aria-pressed",
        String(button.dataset["device"] === device),
      );
    }
  };

  const applyBusy = (value: boolean): void => {
    busy = value;
    renderButton.disabled = value;
    renderButton.setAttribute("aria-busy", String(value));
    renderLabel.textContent = value ? "Rendering…" : "Render";
  };

  select.value = options.initialSampleId;
  select.addEventListener("change", () => {
    options.onSelectSample(select.value);
  });

  for (const button of segments) {
    button.addEventListener("click", () => {
      const device = button.dataset["device"] as Device | undefined;
      if (device) {
        options.onDeviceChange(device);
      }
    });
  }

  renderButton.addEventListener("click", () => {
    if (!busy) {
      options.onRender();
    }
  });
  copyButton.addEventListener("click", options.onCopy);
  downloadButton.addEventListener("click", options.onDownload);

  applyDevice(options.initialDevice);

  return {
    element,
    setBusy: applyBusy,
    setDevice: applyDevice,
    setSampleId(id: string) {
      select.value = id;
    },
  };
}

/** Escape text interpolated into element content. */
function escapeText(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

/** Escape text interpolated into a quoted attribute. */
function escapeAttribute(value: string): string {
  return escapeText(value).replace(/"/g, "&quot;");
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
    throw new Error(`Toolbar element not found: ${selector}`);
  }
  return element;
}
