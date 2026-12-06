import { describe, expect, it } from "vitest";

import { DEFAULT_SAMPLE_ID, getSample, samples } from "../src/data/samples";

describe("samples fixture", () => {
  it("exposes seven samples", () => {
    expect(samples).toHaveLength(7);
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
