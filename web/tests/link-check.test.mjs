import { mkdir, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import { afterEach, describe, expect, it } from "vitest";

import {
  checkLinks,
  extractLinks,
  isExternalLink,
  resolveCandidatePaths,
} from "../scripts/check-links.mjs";

const roots = [];

/**
 * Create a temporary site tree from a relative-path -> content map.
 *
 * @param {Record<string, string>} files
 * @returns {Promise<string>}
 */
async function createSite(files) {
  const root = await mkdtemp(path.join(tmpdir(), "amail-links-"));
  roots.push(root);
  for (const [relative, content] of Object.entries(files)) {
    const absolute = path.join(root, relative);
    await mkdir(path.dirname(absolute), { recursive: true });
    await writeFile(absolute, content, "utf8");
  }
  return root;
}

afterEach(async () => {
  await Promise.all(
    roots.splice(0).map((root) => rm(root, { recursive: true, force: true })),
  );
});

describe("extractLinks", () => {
  it("collects href and src values from double- and single-quoted attributes", () => {
    const html =
      '<a href="a.html">A</a><img src="./b.png" alt=""><link href=\'/amail_md/c.css\'>';

    expect(extractLinks(html)).toEqual(["a.html", "./b.png", "/amail_md/c.css"]);
  });

  it("ignores HTML shown inside code, pre, script and style blocks", () => {
    const html =
      '<a href="real.html">Real</a>' +
      '<pre><code>&lt;a href="/sample"&gt;</code></pre>' +
      '<p><code>href="inline-sample"</code></p>' +
      '<script>const html = \'href="scripted"\';</script>' +
      '<style>/* href="styled" */</style>';

    expect(extractLinks(html)).toEqual(["real.html"]);
  });
});

describe("isExternalLink", () => {
  it("skips schemes, protocol-relative URLs and anchors", () => {
    expect(isExternalLink("https://example.com")).toBe(true);
    expect(isExternalLink("http://example.com")).toBe(true);
    expect(isExternalLink("mailto:team@example.com")).toBe(true);
    expect(isExternalLink("data:image/png;base64,AAAA")).toBe(true);
    expect(isExternalLink("javascript:void(0)")).toBe(true);
    expect(isExternalLink("//cdn.example.com/x.js")).toBe(true);
    expect(isExternalLink("#top")).toBe(true);
  });

  it("keeps relative and /amail_md/ links", () => {
    expect(isExternalLink("./a.html")).toBe(false);
    expect(isExternalLink("../")).toBe(false);
    expect(isExternalLink("/amail_md/docs/")).toBe(false);
  });
});

describe("resolveCandidatePaths", () => {
  it("maps an /amail_md/ absolute link back into the artifact root", () => {
    expect(resolveCandidatePaths("/amail_md/docs/", "index.html")).toEqual([
      "docs/index.html",
    ]);
  });

  it("resolves the docs parent link to the playground index", () => {
    expect(resolveCandidatePaths("../", "docs/index.html")).toEqual([
      "index.html",
    ]);
  });

  it("resolves a parent link from a nested docs page", () => {
    expect(resolveCandidatePaths("../", "docs/guide/index.html")).toEqual([
      "docs/index.html",
    ]);
  });

  it("tries the extensionless directory index", () => {
    expect(resolveCandidatePaths("getting-started/", "index.html")).toEqual([
      "getting-started/index.html",
    ]);
    expect(resolveCandidatePaths("guide", "docs/index.html")).toEqual([
      "docs/guide",
      "docs/guide.html",
      "docs/guide/index.html",
    ]);
  });

  it("rejects a link that escapes the artifact root", () => {
    expect(resolveCandidatePaths("../../outside", "index.html")).toEqual([]);
  });
});

describe("checkLinks", () => {
  it("reports no problems for a complete artifact", async () => {
    const root = await createSite({
      "index.html":
        '<a href="/amail_md/docs/">Docs</a>' +
        '<script src="/amail_md/assets/app.js"></script>',
      "assets/app.js": "",
      "docs/index.html":
        '<a href="../">Playground</a>' +
        '<link href="./assets/site.css">' +
        '<a href="guide/">Guide</a>',
      "docs/assets/site.css": "",
      "docs/guide/index.html": '<a href="../">Up</a>',
    });

    const result = await checkLinks(root);

    expect(result.pagesScanned).toBe(3);
    expect(result.broken).toEqual([]);
    expect(result.missingRequired).toEqual([]);
  });

  it("lists every offending page and link", async () => {
    const root = await createSite({
      "index.html": '<a href="/amail_md/docs/">Docs</a>',
      "docs/index.html":
        '<a href="../">Playground</a>' + '<a href="./missing/">Broken</a>',
    });

    const result = await checkLinks(root);

    expect(result.broken).toEqual([
      { page: "docs/index.html", link: "./missing/" },
    ]);
  });

  it("requires the docs home to link back to the playground", async () => {
    const root = await createSite({
      "index.html": '<a href="/amail_md/docs/">Docs</a>',
      "docs/index.html": '<a href="./">Docs home</a>',
    });

    const result = await checkLinks(root);

    expect(result.broken).toEqual([]);
    expect(result.missingRequired).toEqual([
      { page: "docs/index.html", href: "../" },
    ]);
  });
});
