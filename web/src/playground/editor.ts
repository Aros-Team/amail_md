/**
 * Line-numbered Markdown editor with a synchronized highlight overlay.
 *
 * A transparent `<textarea>` receives input while an escaped `<pre>` underneath
 * draws the highlighted source. Both layers use identical typography and the
 * scroll position is copied from the textarea, so the caret, selection and
 * highlight stay aligned. HTML and Text tabs show read-only render output.
 */

import { highlightMarkdown } from "./highlight";
import { lineCount, type Tab } from "./state";

/** Options accepted by {@link createEditor}. */
export interface EditorOptions {
  /** Initial Markdown source. */
  value: string;
  /** Filename shown on the right of the tab bar. */
  filename: string;
  /** Called on every edit with the new Markdown source. */
  onInput: (value: string) => void;
  /** Called by the `Ctrl`/`Cmd` + `Enter` shortcut. */
  onRender: () => void;
  /** Called when the user activates a tab. */
  onTabChange: (tab: Tab) => void;
}

/** Imperative handle returned by {@link createEditor}. */
export interface EditorHandle {
  /** Section element to append to the workspace. */
  element: HTMLElement;
  /** The editable textarea, useful for focus management. */
  textarea: HTMLTextAreaElement;
  /** Replace the Markdown source and its overlay. */
  setValue(value: string): void;
  /** Store the output of a read-only tab. */
  setOutput(tab: Exclude<Tab, "markdown">, content: string): void;
  /** Activate a tab without firing {@link EditorOptions.onTabChange}. */
  setTab(tab: Tab): void;
  /** Update the filename label. */
  setFilename(filename: string): void;
  /** Move keyboard focus into the editor. */
  focus(): void;
}

/** Monotonic suffix so multiple editors on one page keep unique ARIA ids. */
let editorSequence = 0;

/** Tabs rendered in the editor bar, in display order. */
const TABS: ReadonlyArray<{ id: Tab; label: string }> = [
  { id: "markdown", label: "Markdown" },
  { id: "html", label: "HTML" },
  { id: "text", label: "Text" },
];

/**
 * Create the editor pane.
 *
 * @param options - Initial value, callbacks and filename.
 * @returns A handle exposing the element and update methods.
 */
export function createEditor(options: EditorOptions): EditorHandle {
  const suffix = (editorSequence += 1);
  const id = (tab: Tab): string => `pg-tab-${tab}-${suffix}`;
  const panelId = (tab: Tab): string => `pg-panel-${tab}-${suffix}`;

  const section = document.createElement("section");
  section.className = "pg-editor";
  section.innerHTML = `
    <div class="pg-editor__tabs" role="tablist" aria-label="Editor output">
      ${TABS.map(
        (tab) => `
        <button class="pg-tab" type="button" role="tab"
                id="${id(tab.id)}" aria-controls="${panelId(tab.id)}"
                data-tab="${tab.id}">${tab.label}</button>`,
      ).join("")}
      <span class="pg-editor__filename"></span>
    </div>
    <div class="pg-editor__body">
      <div class="pg-editor__gutter" aria-hidden="true"></div>
      <div class="pg-editor__panels">
        <div class="pg-editor__panel" role="tabpanel"
             id="${panelId("markdown")}" aria-labelledby="${id("markdown")}">
          <pre class="pg-editor__highlight" aria-hidden="true"><code></code></pre>
          <textarea class="pg-editor__input" aria-label="Markdown source"
                    spellcheck="false" autocapitalize="off"
                    autocomplete="off" wrap="off"></textarea>
        </div>
        <div class="pg-editor__panel" role="tabpanel"
             id="${panelId("html")}" aria-labelledby="${id("html")}" hidden>
          <pre class="pg-editor__output"><code></code></pre>
        </div>
        <div class="pg-editor__panel" role="tabpanel"
             id="${panelId("text")}" aria-labelledby="${id("text")}" hidden>
          <pre class="pg-editor__output"><code></code></pre>
        </div>
      </div>
    </div>`;

  const tabs = Array.from(
    section.querySelectorAll<HTMLButtonElement>(".pg-tab"),
  );
  const gutter = requireElement<HTMLElement>(section, ".pg-editor__gutter");
  const highlight = requireElement<HTMLElement>(
    section,
    ".pg-editor__highlight",
  );
  const highlightCode = requireElement<HTMLElement>(
    highlight,
    "code",
  );
  const textarea = requireElement<HTMLTextAreaElement>(
    section,
    ".pg-editor__input",
  );
  const filename = requireElement<HTMLElement>(
    section,
    ".pg-editor__filename",
  );
  const panels = new Map<Tab, HTMLElement>();
  for (const tab of TABS) {
    panels.set(
      tab.id,
      requireElement<HTMLElement>(section, `#${panelId(tab.id)}`),
    );
  }
  const outputCodes = new Map<Tab, HTMLElement>();
  for (const tab of TABS) {
    if (tab.id === "markdown") {
      continue;
    }
    const panel = panels.get(tab.id);
    if (panel) {
      outputCodes.set(tab.id, requireElement<HTMLElement>(panel, "code"));
    }
  }

  let activeTab: Tab = "markdown";
  const outputs: Record<Exclude<Tab, "markdown">, string> = {
    html: "",
    text: "",
  };

  const refreshGutter = (): void => {
    const source = activeTab === "markdown" ? textarea.value : outputs[activeTab];
    const count = lineCount(source);
    gutter.innerHTML = Array.from(
      { length: count },
      (_unused, index) => `<span>${index + 1}</span>`,
    ).join("");
  };

  const refreshHighlight = (): void => {
    highlightCode.innerHTML = highlightMarkdown(textarea.value);
    refreshGutter();
  };

  const syncScroll = (): void => {
    highlight.scrollTop = textarea.scrollTop;
    highlight.scrollLeft = textarea.scrollLeft;
    gutter.scrollTop = textarea.scrollTop;
  };

  const applyTab = (tab: Tab): void => {
    activeTab = tab;
    for (const button of tabs) {
      const selected = button.dataset["tab"] === tab;
      button.setAttribute("aria-selected", String(selected));
    }
    for (const [panelTab, panel] of panels) {
      panel.hidden = panelTab !== tab;
    }
    refreshGutter();
    syncScroll();
  };

  textarea.addEventListener("input", () => {
    highlightCode.innerHTML = highlightMarkdown(textarea.value);
    refreshGutter();
    options.onInput(textarea.value);
  });

  textarea.addEventListener("scroll", syncScroll);

  textarea.addEventListener("keydown", (event) => {
    if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
      event.preventDefault();
      options.onRender();
    }
  });

  for (const button of tabs) {
    button.addEventListener("click", () => {
      const tab = button.dataset["tab"] as Tab | undefined;
      if (!tab) {
        return;
      }
      options.onTabChange(tab);
      applyTab(tab);
      if (tab === "markdown") {
        textarea.focus();
      }
    });
  }

  filename.textContent = options.filename;
  textarea.value = options.value;
  highlightCode.innerHTML = highlightMarkdown(options.value);
  applyTab("markdown");
  refreshHighlight();

  return {
    element: section,
    textarea,
    setValue(value: string) {
      textarea.value = value;
      refreshHighlight();
      textarea.scrollTop = 0;
      textarea.scrollLeft = 0;
      syncScroll();
    },
    setOutput(tab, content) {
      outputs[tab] = content;
      const code = outputCodes.get(tab);
      if (code) {
        code.textContent = content;
      }
      if (activeTab === tab) {
        refreshGutter();
      }
    },
    setTab(tab: Tab) {
      applyTab(tab);
    },
    setFilename(value: string) {
      filename.textContent = value;
    },
    focus() {
      if (activeTab === "markdown") {
        textarea.focus();
      }
    },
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
    throw new Error(`Editor element not found: ${selector}`);
  }
  return element;
}
