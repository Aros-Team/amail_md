/**
 * Typed access to the generated playground samples.
 *
 * The JSON fixture is produced at build time by the real Python library
 * (`scripts/export_playground_samples.py`). This module is the only place the
 * rest of the app reads it, so the generated shape stays in one contract.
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
