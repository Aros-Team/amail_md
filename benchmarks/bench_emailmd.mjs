#!/usr/bin/env node
/**
 * Benchmark emailmd rendering across the representative markdown cases.
 *
 * Prints a JSON array of metrics on stdout and nothing else, so the Python
 * runner can parse it.
 */

import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

import { render } from "emailmd";

const CASE_DIR = join(dirname(fileURLToPath(import.meta.url)), "cases");
const PACKAGE_DIR = dirname(fileURLToPath(import.meta.url));
const CASES = ["small", "medium", "large"];
const DEFAULT_WARMUP = 10;
const DEFAULT_RUNS = 100;

/**
 * Read a numeric command-line option.
 *
 * @param {string} name Option name without the leading dashes.
 * @param {number} fallback Value used when the option is absent.
 * @returns {number} The parsed value.
 */
function readNumberArg(name, fallback) {
  const index = process.argv.indexOf(`--${name}`);
  if (index === -1) {
    return fallback;
  }
  const value = Number(process.argv[index + 1]);
  if (!Number.isInteger(value) || value < 0) {
    throw new Error(`--${name} must be a non-negative integer`);
  }
  return value;
}

/**
 * Return the nearest-rank percentile of a list of numbers.
 *
 * @param {number[]} values Measured durations.
 * @param {number} fraction Percentile in the 0..1 range.
 * @returns {number} The percentile value.
 */
function percentile(values, fraction) {
  if (values.length === 0) {
    throw new Error("values must not be empty");
  }
  const ordered = [...values].sort((a, b) => a - b);
  const rank = Math.ceil(fraction * ordered.length);
  return ordered[Math.max(0, Math.min(ordered.length - 1, rank - 1))];
}

/**
 * Measure render for one case.
 *
 * @param {string} name Case name.
 * @param {string} source Markdown source.
 * @param {number} warmup Warmup iterations.
 * @param {number} runs Measured iterations.
 * @returns {Promise<object>} Metrics for the case.
 */
async function benchCase(name, source, warmup, runs) {
  let result = { html: "" };
  for (let index = 0; index < warmup; index += 1) {
    result = await render(source);
  }

  const durationsMs = [];
  for (let index = 0; index < runs; index += 1) {
    const start = process.hrtime.bigint();
    result = await render(source);
    durationsMs.push(Number(process.hrtime.bigint() - start) / 1_000_000);
  }

  const totalMs = durationsMs.reduce((sum, value) => sum + value, 0);
  return {
    tool: "emailmd",
    toolVersion: JSON.parse(
      readFileSync(join(PACKAGE_DIR, "node_modules", "emailmd", "package.json"), "utf8"),
    ).version,
    runtime: `node ${process.version}`,
    case: name,
    warmup,
    runs,
    meanMs: totalMs / runs,
    p95Ms: percentile(durationsMs, 0.95),
    opsPerSec: (runs * 1000) / totalMs,
    htmlLength: result.html.length,
  };
}

async function main() {
  const warmup = readNumberArg("warmup", DEFAULT_WARMUP);
  const runs = readNumberArg("runs", DEFAULT_RUNS);
  const requested = process.argv
    .slice(2)
    .filter((arg) => CASES.includes(arg));
  const cases = requested.length > 0 ? requested : CASES;

  const results = [];
  for (const name of cases) {
    const source = readFileSync(join(CASE_DIR, `${name}.md`), "utf8");
    results.push(await benchCase(name, source, warmup, runs));
  }
  process.stdout.write(`${JSON.stringify(results)}\n`);
}

await main();
