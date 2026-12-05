import { describe, expect, it } from "vitest";

import { apiBaseFromEnv } from "../src/api/client";
import type { FetchLike } from "../src/api/types";
import { createLiveRenderHandler } from "../src/lib/live";
import { docsHref, joinBase } from "../src/lib/paths";

describe("createLiveRenderHandler", () => {
  it("returns undefined when no API base is configured", () => {
    expect(createLiveRenderHandler(null)).toBeUndefined();
    expect(createLiveRenderHandler(undefined)).toBeUndefined();
    expect(createLiveRenderHandler("   ")).toBeUndefined();
  });

  it("returns undefined when apiBaseFromEnv normalizes the value to null", () => {
    expect(createLiveRenderHandler(apiBaseFromEnv(""))).toBeUndefined();
  });

  it("posts the current markdown to {base}/render through the injected fetch", async () => {
    const calls: Array<{ url: string; init: RequestInit | undefined }> = [];
    const fetchImpl: FetchLike = async (input, init) => {
      calls.push({ url: String(input), init });
      return new Response(
        JSON.stringify({ html: "<p>Live</p>", text: "Live" }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    };

    const handler = createLiveRenderHandler("https://api.example.com/", {
      fetchImpl,
    });
    expect(handler).toBeTypeOf("function");

    const result = await handler!("**hi**", new AbortController().signal);

    expect(calls).toHaveLength(1);
    expect(calls[0]?.url).toBe("https://api.example.com/render");
    expect(calls[0]?.init?.method).toBe("POST");
    expect(calls[0]?.init?.headers).toEqual({
      "Content-Type": "application/json",
    });
    expect(calls[0]?.init?.body).toBe(JSON.stringify({ markdown: "**hi**" }));
    expect(result.html).toBe("<p>Live</p>");
    expect(result.text).toBe("Live");
  });

  it("builds a working handler from a raw environment value", async () => {
    const seen: string[] = [];
    const fetchImpl: FetchLike = async (input) => {
      seen.push(String(input));
      return new Response(JSON.stringify({ html: "<h1>Env</h1>" }));
    };

    const handler = createLiveRenderHandler(
      apiBaseFromEnv(" https://amsvc-abc.a.run.app/// "),
      { fetchImpl },
    );

    expect(handler).toBeTypeOf("function");
    await handler!("# Env", new AbortController().signal);
    expect(seen).toEqual(["https://amsvc-abc.a.run.app/render"]);
  });
});

describe("docs and playground paths under the Pages base", () => {
  it("resolves both entry points from the /amail_md/ base", () => {
    expect(joinBase("/amail_md/", "")).toBe("/amail_md/");
    expect(docsHref("/amail_md/")).toBe("/amail_md/docs/");
  });

  it("keeps the same paths at the development root", () => {
    expect(joinBase("/", "")).toBe("/");
    expect(docsHref("/")).toBe("/docs/");
  });
});
