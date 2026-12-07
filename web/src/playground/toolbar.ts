/**
 * Playground toolbar: visible examples strip, device control and actions.
 *
 * The examples strip lives inside the workspace; there is no separate gallery
 * page or route. It renders one chip per curated sample in fixture order, each
 * with a palette dot resolved from the sample theme and its label. The active
 * chip is marked with `aria-pressed="true"` and is the single tab stop; pointer
 * clicks, Enter/Space on a focused chip and ArrowLeft/ArrowRight navigation all
 * call `onSelectSample`. The strip scrolls horizontally on narrow screens and
 * `setSampleId` reflects an external selection without firing the callback.
 *
 * The toolbar is a dumb renderer: it forwards user intent to the callbacks
 * provided by {@link mountPlayground} and exposes setters for external state
 * changes. It owns no rendering or request logic.
 */

import { exampleItems, type Sample } from "../data/samples";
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
    <div class="pg-examples">
      <span class="pg-examples__title" id="pg-examples-title">Examples</span>
      <div class="pg-examples__track" role="group"
           aria-labelledby="pg-examples-title">
        ${exampleItems(options.samples)
          .map(
            (item) =>
              `<button class="pg-example" type="button" ` +
              `data-sample-id="${escapeAttribute(item.id)}" ` +
              `aria-pressed="false">` +
              `<span class="pg-example__dot" aria-hidden="true" ` +
              `style="background-color: ${item.accent}"></span>` +
              `<span class="pg-example__label">${escapeText(item.label)}</span>` +
              `</button>`,
          )
          .join("")}
      </div>
    </div>

    <div class="pg-toolbar__controls">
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
      </div>
    </div>`;

  const exampleTrack = requireElement<HTMLElement>(
    element,
    ".pg-examples__track",
  );
  const examples = Array.from(
    element.querySelectorAll<HTMLButtonElement>(".pg-example"),
  );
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

  const applySample = (id: string): void => {
    let activeChip: HTMLButtonElement | null = null;
    for (const chip of examples) {
      const active = chip.dataset["sampleId"] === id;
      chip.setAttribute("aria-pressed", String(active));
      chip.tabIndex = active ? 0 : -1;
      if (active) {
        activeChip = chip;
      }
    }
    if (activeChip && exampleTrack.clientWidth > 0) {
      const chipStart = activeChip.offsetLeft;
      const chipEnd = chipStart + activeChip.offsetWidth;
      if (chipStart < exampleTrack.scrollLeft) {
        exampleTrack.scrollLeft = chipStart;
      } else if (chipEnd > exampleTrack.scrollLeft + exampleTrack.clientWidth) {
        exampleTrack.scrollLeft = chipEnd - exampleTrack.clientWidth;
      }
    }
  };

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

  for (const chip of examples) {
    chip.addEventListener("click", () => {
      const id = chip.dataset["sampleId"];
      if (id) {
        options.onSelectSample(id);
      }
    });
  }

  exampleTrack.addEventListener("keydown", (event) => {
    const current = (event.target as Element | null)?.closest<HTMLButtonElement>(
      ".pg-example",
    );
    if (!current) {
      return;
    }
    const index = examples.indexOf(current);
    if (index === -1) {
      return;
    }

    let nextIndex = index;
    switch (event.key) {
      case "ArrowRight":
      case "ArrowDown":
        nextIndex = (index + 1) % examples.length;
        break;
      case "ArrowLeft":
      case "ArrowUp":
        nextIndex = (index - 1 + examples.length) % examples.length;
        break;
      case "Home":
        nextIndex = 0;
        break;
      case "End":
        nextIndex = examples.length - 1;
        break;
      default:
        return;
    }

    const next = examples[nextIndex];
    if (!next) {
      return;
    }
    event.preventDefault();
    const id = next.dataset["sampleId"];
    if (id) {
      options.onSelectSample(id);
    }
    next.focus();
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

  applySample(options.initialSampleId);
  applyDevice(options.initialDevice);

  return {
    element,
    setBusy: applyBusy,
    setDevice: applyDevice,
    setSampleId: applySample,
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
