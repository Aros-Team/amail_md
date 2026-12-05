#!/usr/bin/env node
/**
 * Dependency-free internal link checker for the single Pages artifact.
 *
 * The site is built into `site/`: the playground at the artifact root and the
 * Zensical docs under `site/docs/`. This script walks every HTML file, extracts
 * `href`/`src` values, skips external URLs and resolves the rest to on-disk
 * files using the `/amail_md/` base. It also enforces the docs-to-playground
 * cross-link. Exit code 0 means the artifact is internally consistent; 1 lists
 * every offending page and link.
 */

import { readdir, readFile, stat } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

/** Public GitHub Pages base for the artifact. */
export const SITE_BASE = "/amail_md";

/** Cross-links that must exist in the built artifact. */
export const REQUIRED_CROSS_LINKS = [
  { page: "docs/index.html", href: "../" },
];

/** URL schemes that never point at a local file. */
const EXTERNAL_SCHEMES = [
  "http:",
  "https:",
  "mailto:",
  "tel:",
  "data:",
  "javascript:",
  "blob:",
];

/** Match quoted `href` and `src` attribute values. */
const LINK_PATTERN = /\b(?:href|src)\s*=\s*(?:"([^"]*)"|'([^']*)')/gi;

/** Regions whose text is code or script, never a navigable link. */
const IGNORED_BLOCK_PATTERN =
  /<(pre|code|script|style)\b[^>]*>[\s\S]*?<\/\1\s*>/gi;

/**
 * Remove code and script regions so sample HTML is not mistaken for links.
 *
 * @param html - HTML source.
 * @returns The document with code/script bodies removed.
 */
export function stripCodeBlocks(html) {
  return html.replace(IGNORED_BLOCK_PATTERN, "");
}

/**
 * Extract the raw `href` and `src` values from an HTML document.
 *
 * Code samples that show `<a href="...">` are ignored, because they are text
 * content, not real navigation.
 *
 * @param html - HTML source.
 * @returns Attribute values in document order.
 */
export function extractLinks(html) {
  const links = [];
  for (const match of stripCodeBlocks(html).matchAll(LINK_PATTERN)) {
    const value = match[1] ?? match[2] ?? "";
    links.push(value);
  }
  return links;
}

/**
 * Report whether a link points outside the artifact.
 *
 * @param value - Raw attribute value.
 * @returns `true` for schemes, protocol-relative URLs and anchors.
 */
export function isExternalLink(value) {
  const link = value.trim();
  if (link === "" || link.startsWith("#") || link.startsWith("//")) {
    return true;
  }
  const lower = link.toLowerCase();
  return EXTERNAL_SCHEMES.some((scheme) => lower.startsWith(scheme));
}

/** Strip the query string and fragment used only for in-page navigation. */
function stripUrlSuffix(value) {
  return value.split("#")[0].split("?")[0];
}

/**
 * Resolve a local link to candidate paths relative to the artifact root.
 *
 * Candidates are tried in order, so callers test for files until one exists.
 * `/amail_md/...` is mapped back to `site/...`; other root-absolute paths are
 * rejected because they would escape the project base on GitHub Pages.
 *
 * @param link - Raw attribute value.
 * @param pageRelative - POSIX path of the page relative to the artifact root.
 * @returns Candidate paths, or an empty array when the link escapes the root.
 */
export function resolveCandidatePaths(link, pageRelative) {
  const raw = stripUrlSuffix(link.trim());
  if (raw === "") {
    return [];
  }

  let relative;
  if (raw.startsWith("/")) {
    if (raw === SITE_BASE || raw === `${SITE_BASE}/`) {
      relative = "";
    } else if (raw.startsWith(`${SITE_BASE}/`)) {
      relative = raw.slice(SITE_BASE.length + 1);
    } else {
      return [];
    }
  } else {
    relative = path.posix.normalize(
      path.posix.join(path.posix.dirname(pageRelative), raw),
    );
    if (relative === ".." || relative.startsWith("../")) {
      return [];
    }
  }

  relative = relative.replace(/\/+$/, "");
  if (relative === ".") {
    relative = "";
  }

  const pointsAtDirectory = raw.endsWith("/") || relative === "";
  if (pointsAtDirectory) {
    const directory = relative === "" ? "" : `${relative}/`;
    return [`${directory}index.html`];
  }

  return [relative, `${relative}.html`, `${relative}/index.html`];
}

/** Return true when a path is an existing regular file. */
async function isFile(candidate) {
  try {
    return (await stat(candidate)).isFile();
  } catch {
    return false;
  }
}

/** Recursively collect HTML files under a directory. */
async function collectHtmlFiles(root) {
  const files = [];
  const entries = await readdir(root, { withFileTypes: true });
  for (const entry of entries) {
    const absolute = path.join(root, entry.name);
    if (entry.isDirectory()) {
      files.push(...(await collectHtmlFiles(absolute)));
    } else if (entry.isFile() && entry.name.endsWith(".html")) {
      files.push(absolute);
    }
  }
  return files;
}

/**
 * Check every internal link in a built artifact.
 *
 * @param rootDir - Directory that maps to the `/amail_md/` site root.
 * @returns Pages scanned, broken links and missing required cross-links.
 */
export async function checkLinks(rootDir) {
  const root = path.resolve(rootDir);
  const pages = (await collectHtmlFiles(root)).sort();
  const broken = [];
  const missingRequired = [];

  for (const page of pages) {
    const pageRelative = path.relative(root, page).split(path.sep).join("/");
    const html = await readFile(page, "utf8");
    for (const link of extractLinks(html)) {
      if (isExternalLink(link)) {
        continue;
      }

      const candidates = resolveCandidatePaths(link, pageRelative);
      let found = false;
      for (const candidate of candidates) {
        if (await isFile(path.join(root, candidate))) {
          found = true;
          break;
        }
      }
      if (!found) {
        broken.push({ page: pageRelative, link });
      }
    }
  }

  for (const required of REQUIRED_CROSS_LINKS) {
    const page = path.join(root, required.page);
    if (!(await isFile(page))) {
      missingRequired.push({ ...required });
      continue;
    }
    const html = await readFile(page, "utf8");
    const target = [`href="${required.href}"`, `href='${required.href}'`];
    if (!target.some((needle) => html.includes(needle))) {
      missingRequired.push({ ...required });
    }
  }

  return { pagesScanned: pages.length, broken, missingRequired };
}

/** Print results and return the process exit code. */
function report(result) {
  if (result.broken.length === 0 && result.missingRequired.length === 0) {
    console.log(
      `[check-links] ${result.pagesScanned} pages scanned, 0 broken links`,
    );
    return 0;
  }

  if (result.broken.length > 0) {
    console.error(`[check-links] ${result.broken.length} broken link(s):`);
    for (const item of result.broken) {
      console.error(`  ${item.page} -> ${item.link}`);
    }
  }
  if (result.missingRequired.length > 0) {
    console.error(
      `[check-links] ${result.missingRequired.length} missing cross-link(s):`,
    );
    for (const item of result.missingRequired) {
      console.error(`  ${item.page} must contain href="${item.href}"`);
    }
  }
  return 1;
}

/** Run the checker from the command line. */
async function main() {
  const root = process.argv[2]
    ? path.resolve(process.argv[2])
    : fileURLToPath(new URL("../../site/", import.meta.url));

  if (!(await isFile(path.join(root, "index.html")))) {
    console.error(`[check-links] site/index.html not found under ${root}`);
    return 1;
  }
  return report(await checkLinks(root));
}

const invokedDirectly =
  process.argv[1] !== undefined &&
  import.meta.url === pathToFileURL(process.argv[1]).href;

if (invokedDirectly) {
  main()
    .then((code) => {
      process.exitCode = code;
    })
    .catch((error) => {
      console.error(error);
      process.exitCode = 1;
    });
}
