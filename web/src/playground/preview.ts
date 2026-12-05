/**
 * Sandboxed preview frame for rendered email HTML.
 *
 * Email HTML is untrusted input, so the preview runs inside an `<iframe>` with
 * an empty `sandbox` attribute: scripts, forms and top-level navigation are all
 * blocked, and the document cannot reach the site origin. The document builder
 * and the attribute descriptor are pure so they can be tested without a DOM.
 */

import { escapeHtml } from "./highlight";
import type { Device } from "./state";

/** Default accessible name for the preview frame. */
export const PREVIEW_TITLE = "Email preview";

/** Attributes applied to the sandboxed preview iframe. */
export interface PreviewFrameAttributes {
  /** Empty sandbox: no `allow-scripts`, no same-origin access. */
  sandbox: string;
  /** Do not leak the site URL to remote resources in the email. */
  referrerpolicy: string;
  /** Accessible frame name. */
  title: string;
  /** Defer off-screen preview loads. */
  loading: string;
}

/**
 * Build the iframe attribute set used by {@link createPreview}.
 *
 * The sandbox value is intentionally the empty string. Adding
 * `allow-scripts` would let Markdown execute in the site origin, so it must
 * never appear here.
 *
 * @param title - Accessible frame name.
 * @returns The attribute contract for the preview iframe.
 */
export function previewFrameAttributes(
  title: string = PREVIEW_TITLE,
): PreviewFrameAttributes {
  return {
    sandbox: "",
    referrerpolicy: "no-referrer",
    title,
    loading: "lazy",
  };
}

/**
 * Return the numeric or fluid width for a device.
 *
 * @param device - Preview device.
 * @returns `100%` for desktop, `375` for mobile.
 */
export function deviceWidth(device: Device): "100%" | 375 {
  return device === "mobile" ? 375 : "100%";
}

/**
 * Return the CSS width for a device.
 *
 * @param device - Preview device.
 * @returns `100%` for desktop, `375px` for mobile.
 */
export function deviceWidthCss(device: Device): string {
  return device === "mobile" ? "375px" : "100%";
}

/**
 * Build the document injected into the preview iframe.
 *
 * Complete documents are returned unchanged. Fragments are wrapped in a
 * minimal document that repeats the `no-referrer` policy and escapes the
 * title.
 *
 * @param html - Rendered email HTML or fragment.
 * @param title - Document title; defaults to {@link PREVIEW_TITLE}.
 * @returns A full HTML document string.
 */
export function buildPreviewDocument(
  html: string,
  title: string = PREVIEW_TITLE,
): string {
  if (/^\s*(?:<!doctype\b|<html\b)/i.test(html)) {
    return html;
  }

  return (
    '<!doctype html><html lang="en"><head><meta charset="utf-8">' +
    '<meta name="referrer" content="no-referrer">' +
    `<title>${escapeHtml(title)}</title></head><body>${html}</body></html>`
  );
}

/** Imperative handle returned by {@link createPreview}. */
export interface PreviewHandle {
  /** Section element to append to the workspace. */
  element: HTMLElement;
  /** Sandboxed iframe holding the email document. */
  iframe: HTMLIFrameElement;
  /** Replace the previewed document. */
  setHtml(html: string): void;
  /** Switch the frame between fluid and mobile width. */
  setDevice(device: Device): void;
  /** Update the accessible frame name and document title. */
  setTitle(title: string): void;
}

/**
 * Create the sandboxed preview pane.
 *
 * @param title - Accessible frame name; defaults to {@link PREVIEW_TITLE}.
 * @returns A handle exposing the element and its update methods.
 */
export function createPreview(title: string = PREVIEW_TITLE): PreviewHandle {
  const section = document.createElement("section");
  section.className = "pg-preview";
  section.setAttribute("aria-label", "Email preview");
  section.innerHTML = `
    <div class="pg-preview__header">
      <span class="pg-preview__label">Preview</span>
    </div>
    <div class="pg-preview__stage">
      <div class="pg-preview__device">
        <div class="pg-preview__chrome" aria-hidden="true">
          <span class="pg-preview__dots"><i></i><i></i><i></i></span>
          <span class="pg-preview__url">email-preview</span>
        </div>
        <iframe class="pg-preview__frame"></iframe>
      </div>
    </div>`;

  const iframe = section.querySelector<HTMLIFrameElement>(".pg-preview__frame");
  if (!iframe) {
    throw new Error("Preview frame was not created");
  }

  const stage = section.querySelector<HTMLElement>(".pg-preview__stage");
  const device = section.querySelector<HTMLElement>(".pg-preview__device");

  let currentTitle = title;
  let currentHtml = "";

  const applyAttributes = (): void => {
    const attributes = previewFrameAttributes(currentTitle);
    iframe.setAttribute("sandbox", attributes.sandbox);
    iframe.setAttribute("referrerpolicy", attributes.referrerpolicy);
    iframe.setAttribute("title", attributes.title);
    iframe.setAttribute("loading", attributes.loading);
  };

  const applyDevice = (value: Device): void => {
    section.dataset["device"] = value;
    if (stage) {
      stage.dataset["device"] = value;
    }
    if (device) {
      device.style.maxWidth = deviceWidthCss(value);
    }
  };

  const applyHtml = (): void => {
    iframe.srcdoc = buildPreviewDocument(currentHtml, currentTitle);
  };

  applyAttributes();
  applyDevice("desktop");

  return {
    element: section,
    iframe,
    setHtml(html: string) {
      currentHtml = html;
      applyHtml();
    },
    setDevice(value: Device) {
      applyDevice(value);
    },
    setTitle(value: string) {
      const trimmed = value.trim();
      currentTitle = trimmed === "" ? PREVIEW_TITLE : trimmed;
      applyAttributes();
      applyHtml();
    },
  };
}
