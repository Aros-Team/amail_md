/**
 * Sandboxed preview frame for rendered email HTML.
 *
 * Email HTML is untrusted input, so the preview runs inside an `<iframe>` whose
 * sandbox blocks scripts, forms, same-origin access and top-level navigation.
 * Links may open a separate tab, but they can never replace the preview itself:
 * the injected document sets `<base target="_blank">`.
 *
 * The document builder and the attribute descriptor are pure so they can be
 * tested without a DOM.
 */

import { escapeHtml } from "./highlight";
import type { Device } from "./state";

/** Default accessible name for the preview frame. */
export const PREVIEW_TITLE = "Email preview";

/**
 * Sandbox flags for the preview frame.
 *
 * Popups are allowed so a link clicked in the email opens in a new tab instead
 * of navigating the frame. Scripts, forms, same-origin access and top-level
 * navigation stay blocked.
 */
export const PREVIEW_SANDBOX =
  "allow-popups allow-popups-to-escape-sandbox";

/** `<base>` tag that sends every link to a separate browsing context. */
const BLANK_TARGET_BASE = '<base target="_blank">';

/** Attributes applied to the sandboxed preview iframe. */
export interface PreviewFrameAttributes {
  /** Sandbox flags: popups only, never scripts or same-origin access. */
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
 * `allow-scripts` and `allow-same-origin` must never appear here: a rendered
 * email must not execute code in, or read, the site origin.
 *
 * @param title - Accessible frame name.
 * @returns The attribute contract for the preview iframe.
 */
export function previewFrameAttributes(
  title: string = PREVIEW_TITLE,
): PreviewFrameAttributes {
  return {
    sandbox: PREVIEW_SANDBOX,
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
 * Complete documents keep their markup but receive a `<base target="_blank">`
 * when they do not declare one. Fragments are wrapped in a minimal document
 * that repeats the `no-referrer` policy, escapes the title and carries the same
 * link target.
 *
 * @param html - Rendered email HTML or fragment.
 * @param title - Document title; defaults to {@link PREVIEW_TITLE}.
 * @returns A full HTML document string.
 */
export function buildPreviewDocument(
  html: string,
  title: string = PREVIEW_TITLE,
): string {
  const document = /^\s*(?:<!doctype\b|<html\b)/i.test(html)
    ? html
    : '<!doctype html><html lang="en"><head><meta charset="utf-8">' +
      '<meta name="referrer" content="no-referrer">' +
      `<title>${escapeHtml(title)}</title></head><body>${html}</body></html>`;

  return withBlankLinkTargets(document);
}

/**
 * Add a default `_blank` target without touching documents that already set a
 * base URL.
 *
 * @param document - Complete HTML document.
 * @returns The document with a `<base target="_blank">` in its head.
 */
function withBlankLinkTargets(document: string): string {
  if (/<base\b/i.test(document)) {
    return document;
  }
  if (/<head(\s[^>]*)?>/i.test(document)) {
    return document.replace(
      /<head(\s[^>]*)?>/i,
      (head) => `${head}${BLANK_TARGET_BASE}`,
    );
  }
  if (/<html(\s[^>]*)?>/i.test(document)) {
    return document.replace(
      /<html(\s[^>]*)?>/i,
      (html) => `${html}<head>${BLANK_TARGET_BASE}</head>`,
    );
  }
  return `${BLANK_TARGET_BASE}${document}`;
}

/** Options accepted by {@link createPreview}. */
export interface PreviewOptions {
  /** Accessible frame name; defaults to {@link PREVIEW_TITLE}. */
  title?: string;
  /** Initial preview width; defaults to desktop. */
  initialDevice?: Device;
  /** Called when the user picks a preview width in the header. */
  onDeviceChange?: (device: Device) => void;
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
 * Create the sandboxed preview pane with its desktop/mobile control.
 *
 * @param options - Initial title, device and device-change callback.
 * @returns A handle exposing the element and its update methods.
 */
export function createPreview(options: PreviewOptions = {}): PreviewHandle {
  let currentTitle = options.title ?? PREVIEW_TITLE;
  let currentHtml = "";

  const section = document.createElement("section");
  section.className = "pg-preview";
  section.setAttribute("aria-label", "Email preview");
  section.innerHTML = `
    <div class="pg-preview__header">
      <span class="pg-preview__label">Preview</span>
      <div class="pg-segmented" role="group" aria-label="Preview width">
        <button class="pg-segment" type="button" data-device="desktop">Desktop</button>
        <button class="pg-segment" type="button" data-device="mobile">Mobile</button>
      </div>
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
  const segments = Array.from(
    section.querySelectorAll<HTMLButtonElement>(".pg-segment"),
  );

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
    for (const button of segments) {
      button.setAttribute(
        "aria-pressed",
        String(button.dataset["device"] === value),
      );
    }
  };

  const applyHtml = (): void => {
    iframe.srcdoc = buildPreviewDocument(currentHtml, currentTitle);
  };

  for (const button of segments) {
    button.addEventListener("click", () => {
      const value = button.dataset["device"] as Device | undefined;
      if (value) {
        options.onDeviceChange?.(value);
      }
    });
  }

  applyAttributes();
  applyDevice(options.initialDevice ?? "desktop");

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
