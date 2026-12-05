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
