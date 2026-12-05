import { existsSync, readFileSync, statSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const webRoot = fileURLToPath(new URL("..", import.meta.url));

/**
 * Read a file relative to the web project root.
 *
 * @param relative - Path such as `index.html` or `src/styles/tokens.css`.
 * @returns File contents as UTF-8 text.
 */
function read(relative: string): string {
  return readFileSync(path.join(webRoot, relative), "utf8");
}

interface FontFace {
  family: string;
  weight: string;
  display: string;
  sources: string[];
  formats: string[];
}

/**
 * Extract the `@font-face` blocks from a stylesheet.
 *
 * @param css - Stylesheet source.
 * @returns One parsed record per `@font-face` block, in document order.
 */
function parseFontFaces(css: string): FontFace[] {
  const faces: FontFace[] = [];

  for (const match of css.matchAll(/@font-face\s*\{([^}]*)\}/g)) {
    const body = match[1] ?? "";
    const family = body.match(/font-family:\s*([^;]+);/)?.[1]?.trim() ?? "";
    const weight = body.match(/font-weight:\s*([^;]+);/)?.[1]?.trim() ?? "";
    const display = body.match(/font-display:\s*([^;]+);/)?.[1]?.trim() ?? "";
    const sources = [...body.matchAll(/url\(([^)]+)\)/g)].map((url) =>
      (url[1] ?? "").trim().replace(/^["']|["']$/g, ""),
    );
    const formats = [...body.matchAll(/format\(([^)]+)\)/g)].map((format) =>
      (format[1] ?? "").trim().replace(/^["']|["']$/g, ""),
    );

    faces.push({ family, weight, display, sources, formats });
  }

  return faces;
}

interface CssRule {
  selectors: string[];
  declarations: string;
}

/**
 * Split a selector list on top-level commas, ignoring commas inside `()`.
 *
 * @param selectorText - Raw selector list from a CSS rule.
 * @returns One trimmed selector per entry.
 */
function splitSelectors(selectorText: string): string[] {
  const selectors: string[] = [];
  let depth = 0;
  let current = "";

  for (const char of selectorText) {
    if (char === "(") depth += 1;
    if (char === ")") depth -= 1;
    if (char === "," && depth === 0) {
      selectors.push(current);
      current = "";
    } else {
      current += char;
    }
  }

  selectors.push(current);
  return selectors.map((selector) => selector.trim()).filter(Boolean);
}

/**
 * Parse flat CSS rules (innermost blocks) from a stylesheet source.
 *
 * @param css - Stylesheet source.
 * @returns One record per declaration block, with its parsed selector list.
 */
function parseRules(css: string): CssRule[] {
  const rules: CssRule[] = [];

  for (const match of css.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    const selectors = splitSelectors(match[1] ?? "");
    if (selectors.length === 0) continue;
    rules.push({ selectors, declarations: match[2] ?? "" });
  }

  return rules;
}

/**
 * Report whether a declaration block resets the font to the inherited value.
 *
 * @param declarations - Semicolon-separated declarations of one rule.
 * @returns `true` when `font: inherit` or `font-family: inherit` is present.
 */
function resetsFontToInherit(declarations: string): boolean {
  return declarations
    .split(";")
    .map((entry) => entry.trim())
    .filter(Boolean)
    .some((entry) => {
      const [property, ...rest] = entry.split(":");
      const name = (property ?? "").trim().toLowerCase();
      const value = rest.join(":").trim().toLowerCase();
      return (name === "font" || name === "font-family") && value === "inherit";
    });
}

describe("self-hosted typography", () => {
  it("requests nothing from Google Fonts in index.html", () => {
    const html = read("index.html");

    expect(html).not.toMatch(/fonts\.googleapis\.com/);
    expect(html).not.toMatch(/fonts\.gstatic\.com/);
  });

  it("declares the Inter variable face as a woff2 source with swap", () => {
    const inter = parseFontFaces(read("src/styles/tokens.css")).find(
      (face) => face.family === '"Inter"',
    );

    expect(inter).toEqual({
      family: '"Inter"',
      weight: "100 900",
      display: "swap",
      sources: ["../assets/fonts/InterVariable.woff2"],
      formats: ["woff2"],
    });
  });

  it("declares JetBrains Mono regular and medium as woff2 sources with swap", () => {
    const mono = parseFontFaces(read("src/styles/tokens.css")).filter(
      (face) => face.family === '"JetBrains Mono"',
    );

    expect(mono.map((face) => face.weight)).toEqual(["400", "500"]);
    expect(mono.map((face) => face.display)).toEqual(["swap", "swap"]);
    expect(mono.flatMap((face) => face.sources)).toEqual([
      "../assets/fonts/JetBrainsMono-Regular.woff2",
      "../assets/fonts/JetBrainsMono-Medium.woff2",
    ]);
    expect(mono.flatMap((face) => face.formats)).toEqual(["woff2", "woff2"]);
  });

  it("keeps the sans and mono tokens pointing at the self-hosted families", () => {
    const css = read("src/styles/tokens.css");

    expect(css).toMatch(/--font-sans:\s*[\s\S]*?"Inter"/);
    expect(css).toMatch(/--font-mono:\s*[\s\S]*?"JetBrains Mono"/);
  });

  it("ships the three woff2 fonts and both OFL licenses as non-empty files", () => {
    const files = [
      "src/assets/fonts/InterVariable.woff2",
      "src/assets/fonts/JetBrainsMono-Regular.woff2",
      "src/assets/fonts/JetBrainsMono-Medium.woff2",
      "src/assets/fonts/OFL-Inter.txt",
      "src/assets/fonts/OFL-JetBrainsMono.txt",
    ];

    for (const relative of files) {
      const absolute = path.join(webRoot, relative);
      expect(existsSync(absolute), `missing ${relative}`).toBe(true);
      expect(statSync(absolute).size, `empty ${relative}`).toBeGreaterThan(0);
    }
  });
});

describe("app shell typography", () => {
  it("keeps the body font-family on the sans token", () => {
    const bodyRule = parseRules(read("src/styles/app.css")).find(
      (rule) => rule.selectors.length === 1 && rule.selectors[0] === "body",
    );

    expect(bodyRule).toBeDefined();
    expect(bodyRule?.declarations).toMatch(
      /font-family:\s*var\(--font-sans\)/,
    );
  });

  it("never resets body to the inherited font", () => {
    const offenders = parseRules(read("src/styles/app.css")).filter(
      (rule) =>
        rule.selectors.includes("body") && resetsFontToInherit(rule.declarations),
    );

    expect(offenders).toEqual([]);
  });
});
