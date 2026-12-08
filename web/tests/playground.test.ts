import { describe, expect, expectTypeOf, it } from "vitest";

import {
  DEFAULT_SAMPLE_ID,
  exampleItems,
  samples as fixtureSamples,
  type Sample,
} from "../src/data/samples";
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
  toggleDevice,
} from "../src/playground/state";
import {
  PREVIEW_TITLE,
  buildPreviewDocument,
  deviceWidth,
  deviceWidthCss,
  previewFrameAttributes,
} from "../src/playground/preview";
import { mountPlayground } from "../src/playground/playground";
import type {
  PlaygroundApi,
  PlaygroundOptions,
  RenderHandler,
  RenderResult,
} from "../src/playground/playground";

/** Build a complete sample with sensible defaults. */
function makeSample(overrides: Partial<Sample> = {}): Sample {
  return {
    id: "newsletter",
    label: "Newsletter",
    description: "Fixture sample",
    markdown: "# Quiet software\n",
    html: "<h1>Quiet software</h1>",
    text: "Quiet software",
    warnings: [],
    meta: { accent_color: "#0F766E" },
    ...overrides,
  };
}

describe("createInitialState", () => {
  it("starts on the sample fixture in reference mode", () => {
    const sample = makeSample();
    const state = createInitialState(sample);

    expect(state.sampleId).toBe("newsletter");
    expect(state.baselineMarkdown).toBe(sample.markdown);
    expect(state.markdown).toBe(sample.markdown);
    expect(state.html).toBe(sample.html);
    expect(state.text).toBe(sample.text);
    expect(state.warnings).toEqual(sample.warnings);
    expect(state.activeTab).toBe("markdown");
    expect(state.device).toBe("desktop");
    expect(state.status).toBe("reference");
    expect(state.dirty).toBe(false);
    expect(state.durationMs).toBeNull();
    expect(state.error).toBeNull();
  });
});

describe("selectSample", () => {
  it("replaces markdown, resets the tab and clears dirty while keeping the device", () => {
    const first = makeSample();
    let state = createInitialState(first);
    state = setMarkdown(state, "# Edited");
    state = setTab(state, "html");
    state = setDevice(state, "mobile");

    const replacement = makeSample({
      id: "welcome",
      markdown: "# Welcome\n",
      html: "<h1>Welcome</h1>",
      text: "Welcome",
    });
    const next = selectSample(state, replacement);

    expect(next.sampleId).toBe("welcome");
    expect(next.baselineMarkdown).toBe("# Welcome\n");
    expect(next.markdown).toBe("# Welcome\n");
    expect(next.html).toBe("<h1>Welcome</h1>");
    expect(next.text).toBe("Welcome");
    expect(next.activeTab).toBe("markdown");
    expect(next.dirty).toBe(false);
    expect(next.status).toBe("reference");
    expect(next.device).toBe("mobile");
  });
});

describe("setMarkdown", () => {
  it("tracks dirty when the source differs from the sample baseline", () => {
    const state = createInitialState(makeSample());

    const edited = setMarkdown(state, "# Edited");
    expect(edited.markdown).toBe("# Edited");
    expect(edited.dirty).toBe(true);

    const restored = setMarkdown(edited, "# Quiet software\n");
    expect(restored.dirty).toBe(false);
  });
});

describe("setDevice and toggleDevice", () => {
  it("sets an explicit device and toggles between the two widths", () => {
    const state = createInitialState(makeSample());

    expect(setDevice(state, "mobile").device).toBe("mobile");
    expect(toggleDevice(state).device).toBe("mobile");
    expect(toggleDevice(setDevice(state, "mobile")).device).toBe("desktop");
  });
});

describe("setTab", () => {
  it("switches the active output tab", () => {
    const state = createInitialState(makeSample());

    expect(setTab(state, "html").activeTab).toBe("html");
    expect(setTab(state, "text").activeTab).toBe("text");
    expect(setTab(state, "markdown").activeTab).toBe("markdown");
  });
});

describe("render lifecycle", () => {
  it("moves from rendering to ready and stores the result and duration", () => {
    const state = createInitialState(makeSample());
    const rendering = beginRender(state);
    expect(rendering.status).toBe("rendering");
    expect(rendering.error).toBeNull();

    const result: RenderResult = {
      html: "<p>Live</p>",
      text: "Live",
      meta: {},
      warnings: [
        {
          line: 2,
          column: 1,
          code: "LINK_RELATIVE_URL",
          message: "Link uses a relative URL",
          suggestion: "Use an absolute URL",
          severity: "warning",
        },
      ],
    };
    const ready = renderSucceeded(rendering, result, 12);

    expect(ready.status).toBe("ready");
    expect(ready.html).toBe("<p>Live</p>");
    expect(ready.text).toBe("Live");
    expect(ready.warnings).toEqual(result.warnings);
    expect(ready.durationMs).toBe(12);
    expect(ready.error).toBeNull();
    expect(ready.markdown).toBe(state.markdown);
    expect(ready.dirty).toBe(false);
  });

  it("moves to error while keeping the last rendered HTML", () => {
    const state = createInitialState(makeSample());
    const rendering = beginRender(state);
    const failed = renderFailed(rendering, "The render API could not be reached.");

    expect(failed.status).toBe("error");
    expect(failed.error).toBe("The render API could not be reached.");
    expect(failed.html).toBe(state.html);
    expect(failed.markdown).toBe(state.markdown);
  });
});

describe("statusLabel", () => {
  it("reports the reference fixture, rendering, success and failure states", () => {
    const state = createInitialState(makeSample());

    expect(statusLabel(state)).toBe("Reference output");
    expect(statusLabel(beginRender(state))).toBe("Rendering…");
    expect(
      statusLabel(renderSucceeded(state, { html: "", text: "", warnings: [] }, 3)),
    ).toBe("Rendered in 3 ms");
    expect(
      statusLabel(
        renderSucceeded(
          setMarkdown(state, "  \n "),
          { html: "", text: "", warnings: [] },
          0,
        ),
      ),
    ).toBe("Nothing to render");
    expect(
      statusLabel(
        renderSucceeded(
          state,
          {
            html: "",
            text: "",
            warnings: [
              {
                line: 1,
                column: 1,
                code: "A",
                message: "a",
                suggestion: "a",
                severity: "warning",
              },
              {
                line: 2,
                column: 1,
                code: "B",
                message: "b",
                suggestion: "b",
                severity: "warning",
              },
            ],
          },
          3,
        ),
      ),
    ).toBe("Rendered in 3 ms · 2 warnings");
    expect(statusLabel(renderFailed(state, "boom"))).toBe(
      "Render failed. Showing reference output.",
    );
  });
});

describe("formatLines", () => {
  it("singularizes and pluralizes the line count", () => {
    expect(formatLines("")).toBe("0 lines");
    expect(formatLines("one")).toBe("1 line");
    expect(formatLines("one\ntwo")).toBe("2 lines");
    expect(formatLines("one\r\ntwo\r\nthree")).toBe("3 lines");
  });
});

describe("formatBytes", () => {
  it("scales bytes through B, KB and MB with stable precision", () => {
    expect(formatBytes(0)).toBe("0 B");
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(1024)).toBe("1.0 KB");
    expect(formatBytes(1536)).toBe("1.5 KB");
    expect(formatBytes(10_240)).toBe("10 KB");
    expect(formatBytes(1_048_576)).toBe("1.0 MB");
  });
});

describe("preview frame contract", () => {
  it("allows popups for links while blocking scripts and same-origin access", () => {
    const attributes = previewFrameAttributes();

    expect(attributes.sandbox).toBe(
      "allow-popups allow-popups-to-escape-sandbox",
    );
    expect(attributes.sandbox).not.toContain("allow-scripts");
    expect(attributes.sandbox).not.toContain("allow-same-origin");
    expect(attributes.sandbox).not.toContain("allow-forms");
    expect(attributes.sandbox).not.toContain("allow-top-navigation");
    expect(attributes.referrerpolicy).toBe("no-referrer");
    expect(attributes.title).toBe(PREVIEW_TITLE);
    expect(attributes.loading).toBe("lazy");
  });

  it("accepts a custom title without changing isolation", () => {
    const attributes = previewFrameAttributes("Campaign preview");

    expect(attributes.title).toBe("Campaign preview");
    expect(attributes.sandbox).toBe(
      "allow-popups allow-popups-to-escape-sandbox",
    );
    expect(attributes.referrerpolicy).toBe("no-referrer");
  });

  it("maps desktop to fluid width and mobile to 375px", () => {
    expect(deviceWidth("desktop")).toBe("100%");
    expect(deviceWidth("mobile")).toBe(375);
    expect(deviceWidthCss("desktop")).toBe("100%");
    expect(deviceWidthCss("mobile")).toBe("375px");
  });
});

describe("buildPreviewDocument", () => {
  it("wraps an HTML fragment in a no-referrer document and escapes the title", () => {
    const doc = buildPreviewDocument("<p>Hi</p>", "Preview <x>");

    expect(doc).toBe(
      '<!doctype html><html lang="en"><head><base target="_blank">' +
        '<meta charset="utf-8">' +
        '<meta name="referrer" content="no-referrer">' +
        "<title>Preview &lt;x&gt;</title></head><body><p>Hi</p></body></html>",
    );
  });

  it("keeps a complete document and adds a blank link target", () => {
    const full =
      "<!doctype html><html><head><title>Email</title></head>" +
      "<body><h1>Email</h1></body></html>";

    const doc = buildPreviewDocument(full);

    expect(doc).toContain('<base target="_blank">');
    expect(doc.replace('<base target="_blank">', "")).toBe(full);
  });

  it("creates a head when the document has none", () => {
    const full = "<!doctype html><html><body><h1>Email</h1></body></html>";

    const doc = buildPreviewDocument(full);

    expect(doc).toContain("<head><base target=\"_blank\"></head>");
  });

  it("leaves documents that already declare a base untouched", () => {
    const full =
      '<!doctype html><html><head><base href="https://example.com/">' +
      "</head><body><h1>Email</h1></body></html>";

    expect(buildPreviewDocument(full)).toBe(full);
  });

  it("wraps an empty fragment with an empty body", () => {
    expect(buildPreviewDocument("")).toContain("<body></body>");
  });
});

describe("template gallery metadata", () => {
  it("keeps the active sample inside the gallery items", () => {
    const items = exampleItems(fixtureSamples);
    const initial = createInitialState(makeSample());

    expect(initial.sampleId).toBe(DEFAULT_SAMPLE_ID);
    expect(items[0]?.id).toBe(DEFAULT_SAMPLE_ID);
    expect(items.some((item) => item.id === initial.sampleId)).toBe(true);

    const selected = selectSample(
      initial,
      makeSample({ id: "event-invite", label: "Event invite" }),
    );
    const active = items.find((item) => item.id === selected.sampleId);

    expect(active?.label).toBe("Event invite");
  });
});

describe("playground exports", () => {
  it("exposes mountPlayground and the typed API", () => {
    expect(typeof mountPlayground).toBe("function");
    expect(mountPlayground.length).toBe(2);

    expectTypeOf<PlaygroundApi["getState"]>().toBeFunction();
    expectTypeOf<PlaygroundApi["setSample"]>().parameters.toEqualTypeOf<[string]>();
    expectTypeOf<PlaygroundApi["setMarkdown"]>().parameters.toEqualTypeOf<[string]>();
    expectTypeOf<PlaygroundOptions["samples"]>().toEqualTypeOf<readonly Sample[]>();
    expectTypeOf<RenderHandler>().toEqualTypeOf<
      (markdown: string, signal: AbortSignal) => Promise<RenderResult>
    >();
  });
});
