import { describe, expect, it } from "vitest";

import {
  DEFAULT_SAMPLE_ID,
  exampleItems,
  getSample,
  sampleAccent,
  samples,
} from "../src/data/samples";

const HEX_COLOR = /^#(?:[0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})$/i;

describe("samples fixture", () => {
  it("exposes ten samples", () => {
    expect(samples).toHaveLength(10);
  });

  it("has unique ids", () => {
    const ids = samples.map((sample) => sample.id);
    expect(new Set(ids).size).toBe(ids.length);
  });

  it("includes the default sample id", () => {
    expect(samples.some((sample) => sample.id === DEFAULT_SAMPLE_ID)).toBe(true);
  });

  it("falls back to the default sample for unknown ids", () => {
    expect(getSample("does-not-exist").id).toBe(DEFAULT_SAMPLE_ID);
  });

  it("returns the requested sample for a known id", () => {
    const first = samples[0];
    expect(first).toBeDefined();
    if (!first) throw new Error("expected at least one sample");
    expect(getSample(first.id)).toBe(first);
  });

  it("carries markdown, html and text for every sample", () => {
    for (const sample of samples) {
      expect(sample.markdown.trim().length).toBeGreaterThan(0);
      expect(sample.html.trim().length).toBeGreaterThan(0);
      expect(sample.text.trim().length).toBeGreaterThan(0);
    }
  });
});

describe("sampleAccent", () => {
  it("returns the accent declared by the sample theme", () => {
    const first = samples[0];
    if (!first) throw new Error("expected at least one sample");

    expect(sampleAccent(first)).toBe(first.meta["accent_color"]);
  });

  it("falls back to the studio accent when the theme has no valid hex", () => {
    const first = samples[0];
    if (!first) throw new Error("expected at least one sample");

    expect(sampleAccent({ ...first, meta: {} })).toBe("#0F766E");
    expect(sampleAccent({ ...first, meta: { accent_color: "teal" } })).toBe(
      "#0F766E",
    );
    expect(sampleAccent({ ...first, meta: { accent_color: false } })).toBe(
      "#0F766E",
    );
  });
});

describe("exampleItems", () => {
  it("projects one card per sample in fixture order", () => {
    const items = exampleItems(samples);

    expect(items).toHaveLength(10);
    expect(items.map((item) => item.id)).toEqual(samples.map((sample) => sample.id));
    expect(items.map((item) => item.label)).toEqual(
      samples.map((sample) => sample.label),
    );
    expect(items.map((item) => item.description)).toEqual(
      samples.map((sample) => sample.description),
    );
  });

  it("resolves valid hex colours for every sample", () => {
    for (const item of exampleItems(samples)) {
      expect(item.accent).toMatch(HEX_COLOR);
      expect(item.background).toMatch(HEX_COLOR);
      expect(item.surface).toMatch(HEX_COLOR);
      expect(item.text).toMatch(HEX_COLOR);
    }
  });

  it("uses studio fallbacks when the sample theme is missing", () => {
    const first = samples[0];
    if (!first) throw new Error("expected at least one sample");

    const [item] = exampleItems([{ ...first, meta: {} }]);

    expect(item?.accent).toBe("#0F766E");
    expect(item?.background).toBe("#FAFAF8");
    expect(item?.surface).toBe("#FFFFFF");
    expect(item?.text).toBe("#151A1A");
  });
});
