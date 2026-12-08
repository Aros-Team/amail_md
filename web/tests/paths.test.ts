import { describe, expect, it } from "vitest";

import {
  docsHref,
  joinBase,
  playgroundHref,
  repoHref,
  templatesHref,
} from "../src/lib/paths";

describe("joinBase", () => {
  it("joins the Pages base and a docs path with a single slash", () => {
    expect(joinBase("/amail_md/", "/docs/")).toBe("/amail_md/docs/");
  });

  it("adds the missing slash between base and relative path", () => {
    expect(joinBase("/amail_md", "docs/")).toBe("/amail_md/docs/");
  });

  it("keeps a site-root base from doubling slashes", () => {
    expect(joinBase("/", "/docs/")).toBe("/docs/");
  });

  it("treats an empty base as the site root", () => {
    expect(joinBase("", "assets/app.js")).toBe("/assets/app.js");
  });

  it("resolves the bare root path against a subpath base", () => {
    expect(joinBase("/amail_md/", "/")).toBe("/amail_md/");
    expect(joinBase("/", "/")).toBe("/");
  });

  it("collapses repeated slashes in the joined relative path", () => {
    expect(joinBase("/amail_md/", "//docs//index.html")).toBe(
      "/amail_md/docs/index.html",
    );
  });
});

describe("docsHref", () => {
  it("returns the docs path under the GitHub Pages base", () => {
    expect(docsHref("/amail_md/")).toBe("/amail_md/docs/");
  });

  it("returns the docs path at the site root in development", () => {
    expect(docsHref("/")).toBe("/docs/");
  });

  it("normalises a base without a trailing slash", () => {
    expect(docsHref("/amail_md")).toBe("/amail_md/docs/");
  });
});

describe("playgroundHref", () => {
  it("returns the home root without a template", () => {
    expect(playgroundHref("/amail_md/")).toBe("/amail_md/");
    expect(playgroundHref("/")).toBe("/");
  });

  it("encodes the requested template in the query string", () => {
    expect(playgroundHref("/amail_md/", "event-invite")).toBe(
      "/amail_md/?template=event-invite",
    );
    expect(playgroundHref("/", "invoice")).toBe("/?template=invoice");
  });
});

describe("templatesHref", () => {
  it("returns the templates page under the Pages base", () => {
    expect(templatesHref("/amail_md/")).toBe("/amail_md/templates/");
  });

  it("returns the templates page at the site root in development", () => {
    expect(templatesHref("/")).toBe("/templates/");
  });
});

describe("repoHref", () => {
  it("points at the public GitHub repository", () => {
    expect(repoHref()).toBe("https://github.com/Aros-Team/amail_md");
  });
});
