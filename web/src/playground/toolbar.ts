/**
 * Playground toolbar: copy, download and render actions.
 *
 * The template selector lives on its own `/templates/` page, so the playground
 * toolbar only exposes actions on the current document. The toolbar is a dumb
 * renderer: it forwards user intent to the callbacks provided by
 * {@link mountPlayground} and exposes `setBusy` for the render lifecycle.
 */

/** Options accepted by {@link createToolbar}. */
export interface ToolbarOptions {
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
 * @param options - Action callbacks.
 * @returns A handle exposing the element and the busy setter.
 */
export function createToolbar(options: ToolbarOptions): ToolbarHandle {
  const element = document.createElement("div");
  element.className = "pg-toolbar";
  element.setAttribute("role", "toolbar");
  element.setAttribute("aria-label", "Playground controls");
  element.innerHTML = `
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

  const applyBusy = (value: boolean): void => {
    busy = value;
    renderButton.disabled = value;
    renderButton.setAttribute("aria-busy", String(value));
    renderLabel.textContent = value ? "Rendering…" : "Render";
  };

  renderButton.addEventListener("click", () => {
    if (!busy) {
      options.onRender();
    }
  });
  copyButton.addEventListener("click", options.onCopy);
  downloadButton.addEventListener("click", options.onDownload);

  return {
    element,
    setBusy: applyBusy,
  };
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
