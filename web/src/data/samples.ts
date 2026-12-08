/**
 * Typed access to the generated playground samples.
 *
 * The JSON fixture is produced at build time by the real Python library
 * (`scripts/export_playground_samples.py`). This module is the only place the
 * rest of the app reads it, so the generated shape stays in one contract.
 *
 * The playground template gallery is derived from the same fixture through
 * {@link exampleItems}: one ordered card per sample with a stable id, label,
 * description and validated hex palette colours.
 */

import generated from "./samples.generated.json";

/** A lint or highlighting finding emitted by the Python library. */
export interface SampleWarning {
  /** One-based source line. */
  line: number;
  /** One-based source column. */
  column: number;
  /** Stable rule code such as `LINK_RELATIVE_URL`. */
  code: string;
  /** Human-readable description. */
  message: string;
  /** Suggested fix. */
  suggestion: string;
  /** `error`, `warning` or `info`. */
  severity: string;
}

/** One curated sample rendered by the real Python library. */
export interface Sample {
  /** Stable kebab-case id equal to the source file stem. */
  id: string;
  /** Short name shown in the sample selector. */
  label: string;
  /** One-sentence summary of what the sample demonstrates. */
  description: string;
  /** Exact Markdown source, including theme frontmatter. */
  markdown: string;
  /** Email-safe HTML document produced by `markdown_to_email`. */
  html: string;
  /** Plain-text value returned by `markdown_to_email`. */
  text: string;
  /** Lint and highlighting findings; empty for curated samples. */
  warnings: readonly SampleWarning[];
  /** Resolved theme mapping (font, colors, width). */
  meta: Readonly<Record<string, string | boolean | null>>;
}

/** Shape of the generated fixture file. */
interface SamplePayload {
  /** Fixture schema version exported by the Python generator. */
  schemaVersion: number;
  /** Ordered curated samples. */
  samples: readonly Sample[];
}

const payload = generated as SamplePayload;

/** Ordered curated samples; the selector renders them in this order. */
export const samples: readonly Sample[] = payload.samples;

/** Fixture schema version exported by the Python generator. */
export const SAMPLE_SCHEMA_VERSION = payload.schemaVersion;

/** Sample selected when the playground first loads. */
export const DEFAULT_SAMPLE_ID = "newsletter";

/** One card in the templates gallery. */
export interface ExampleItem {
  /** Stable sample id, used to open it in the playground. */
  id: string;
  /** Visible template name. */
  label: string;
  /** One-sentence summary shown under the name. */
  description: string;
  /** Validated hex accent used for the palette dot and card accents. */
  accent: string;
  /** Validated hex background from the sample theme. */
  background: string;
  /** Validated hex surface from the sample theme. */
  surface: string;
  /** Validated hex text colour from the sample theme. */
  text: string;
}

/** Studio accent used when a sample theme has no valid accent hex. */
const FALLBACK_ACCENT = "#0F766E";

/** Studio paper colour used when a sample theme has no valid background hex. */
const FALLBACK_BACKGROUND = "#FAFAF8";

/** Studio surface colour used when a sample theme has no valid surface hex. */
const FALLBACK_SURFACE = "#FFFFFF";

/** Studio ink used when a sample theme has no valid text hex. */
const FALLBACK_TEXT = "#151A1A";

/** Hex colours accepted from the theme: `#rgb`, `#rrggbb` or `#rrggbbaa`. */
const HEX_COLOR = /^#(?:[0-9a-f]{3}|[0-9a-f]{6}|[0-9a-f]{8})$/i;

/**
 * Resolve the sample used when an unknown id is requested.
 *
 * @returns The default sample, or the first sample when the default is absent.
 */
function resolveFallback(): Sample {
  const fallback =
    samples.find((sample) => sample.id === DEFAULT_SAMPLE_ID) ?? samples[0];
  if (!fallback) {
    throw new Error("samples.generated.json contains no samples");
  }
  return fallback;
}

const fallbackSample: Sample = resolveFallback();

/**
 * Resolve a sample by id, falling back to the default sample.
 *
 * @param id - Requested sample id.
 * @returns The matching sample, or the default when the id is unknown.
 */
export function getSample(id: string): Sample {
  return samples.find((sample) => sample.id === id) ?? fallbackSample;
}

/**
 * Resolve a sample's accent colour as a safe hex string.
 *
 * The value comes from the generated theme mapping, so it is validated before it
 * reaches an inline style. Missing or malformed values fall back to the studio
 * teal accent.
 *
 * @param sample - Curated sample whose theme provides `accent_color`.
 * @returns A validated `#rgb`, `#rrggbb` or `#rrggbbaa` string.
 */
export function sampleAccent(sample: Sample): string {
  return normalizeHex(sample.meta["accent_color"], FALLBACK_ACCENT);
}

/**
 * Resolve a sample's background colour as a safe hex string.
 *
 * @param sample - Curated sample whose theme provides `background_color`.
 * @returns A validated `#rgb`, `#rrggbb` or `#rrggbbaa` string.
 */
function sampleBackground(sample: Sample): string {
  return normalizeHex(sample.meta["background_color"], FALLBACK_BACKGROUND);
}

/**
 * Resolve a sample's surface colour as a safe hex string.
 *
 * @param sample - Curated sample whose theme provides `surface_color`.
 * @returns A validated `#rgb`, `#rrggbb` or `#rrggbbaa` string.
 */
function sampleSurface(sample: Sample): string {
  return normalizeHex(sample.meta["surface_color"], FALLBACK_SURFACE);
}

/**
 * Resolve a sample's text colour as a safe hex string.
 *
 * @param sample - Curated sample whose theme provides `text_color`.
 * @returns A validated `#rgb`, `#rrggbb` or `#rrggbbaa` string.
 */
function sampleText(sample: Sample): string {
  return normalizeHex(sample.meta["text_color"], FALLBACK_TEXT);
}

/**
 * Build the ordered cards for the templates gallery.
 *
 * Every curated sample becomes one card with its stable id, label, description
 * and validated palette colours. The fixture order is preserved.
 *
 * @param source - Samples to project, usually {@link samples}.
 * @returns One {@link ExampleItem} per sample, in the same order.
 */
export function exampleItems(source: readonly Sample[]): readonly ExampleItem[] {
  return source.map((sample) => ({
    id: sample.id,
    label: sample.label,
    description: sample.description,
    accent: sampleAccent(sample),
    background: sampleBackground(sample),
    surface: sampleSurface(sample),
    text: sampleText(sample),
  }));
}

/**
 * Validate a theme colour, falling back when it is not a hex string.
 *
 * @param value - Raw theme value from the generated fixture.
 * @param fallback - Studio colour used when validation fails.
 * @returns The original value when it is hex, otherwise the fallback.
 */
function normalizeHex(value: unknown, fallback: string): string {
  return typeof value === "string" && HEX_COLOR.test(value) ? value : fallback;
}
