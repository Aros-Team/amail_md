import { describe, expect, it } from "vitest";

import {
  DEFAULT_TIMEOUT_MS,
  RenderError,
  apiBaseFromEnv,
  isLiveConfigured,
  renderMarkdown,
} from "../src/api/client";

/** A fetch stub that never settles until its signal aborts. */
function hangingFetch(): typeof fetch {
  return (_input, init) =>
    new Promise<Response>((_resolve, reject) => {
      const abort = () =>
        reject(Object.assign(new Error("aborted"), { name: "AbortError" }));
      if (init?.signal?.aborted) {
        abort();
        return;
      }
      init?.signal?.addEventListener("abort", abort, { once: true });
    });
}

describe("apiBaseFromEnv", () => {
  it("trims surrounding whitespace and trailing slashes", () => {
    expect(apiBaseFromEnv("  https://api.example.com///  ")).toBe(
      "https://api.example.com",
    );
  });

  it("returns null for empty, whitespace-only, or missing values", () => {
    expect(apiBaseFromEnv("")).toBeNull();
    expect(apiBaseFromEnv("   ")).toBeNull();
    expect(apiBaseFromEnv(undefined)).toBeNull();
    expect(apiBaseFromEnv(null)).toBeNull();
  });

  it("keeps an absolute URL untouched apart from trailing slashes", () => {
    expect(apiBaseFromEnv("https://amsvc-abc.a.run.app/")).toBe(
      "https://amsvc-abc.a.run.app",
    );
  });
});

describe("isLiveConfigured", () => {
  it("reports true when a non-empty base URL is configured", () => {
    expect(isLiveConfigured("https://api.example.com")).toBe(true);
  });

  it("reports false when no base URL is configured", () => {
    expect(isLiveConfigured("")).toBe(false);
    expect(isLiveConfigured("   ")).toBe(false);
    expect(isLiveConfigured(undefined)).toBe(false);
  });
});

describe("renderMarkdown success", () => {
  it("posts markdown and parses html, text, meta and warnings", async () => {
    let calledUrl = "";
    let calledInit: RequestInit | undefined;
    const warning = {
      line: 3,
      column: 1,
      code: "LINK_RELATIVE_URL",
      message: "Link uses relative URL",
      suggestion: "Use an absolute URL",
      severity: "warning",
    };
    const fetchImpl = async (
      input: RequestInfo | URL,
      init?: RequestInit,
    ): Promise<Response> => {
      calledUrl = String(input);
      calledInit = init;
      return new Response(
        JSON.stringify({
          html: "<h1>Hello</h1>",
          text: "Hello",
          meta: { accent_color: "#0F766E" },
          warnings: [warning],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      );
    };

    const result = await renderMarkdown("# Hello\n", {
      baseUrl: "https://api.example.com/",
      fetchImpl,
    });

    expect(result).toEqual({
      html: "<h1>Hello</h1>",
      text: "Hello",
      meta: { accent_color: "#0F766E" },
      warnings: [warning],
    });
    expect(calledUrl).toBe("https://api.example.com/render");
    expect(calledInit?.method).toBe("POST");
    expect(calledInit?.headers).toEqual({ "Content-Type": "application/json" });
    expect(calledInit?.body).toBe(JSON.stringify({ markdown: "# Hello\n" }));
  });

  it("defaults text, meta and warnings when the server omits them", async () => {
    const fetchImpl = async (): Promise<Response> =>
      new Response(JSON.stringify({ html: "<p>only html</p>" }), {
        status: 200,
      });

    const result = await renderMarkdown("x", {
      baseUrl: "https://api.example.com",
      fetchImpl,
    });

    expect(result).toEqual({
      html: "<p>only html</p>",
      text: "",
      meta: {},
      warnings: [],
    });
  });
});

describe("renderMarkdown errors", () => {
  it("exposes the detail of a 400 response as an http error", async () => {
    const fetchImpl = async (): Promise<Response> =>
      new Response(JSON.stringify({ detail: "markdown must not be empty" }), {
        status: 400,
        headers: { "Content-Type": "application/json" },
      });

    const promise = renderMarkdown("", {
      baseUrl: "https://api.example.com",
      fetchImpl,
    });

    await expect(promise).rejects.toBeInstanceOf(RenderError);
    await expect(promise).rejects.toMatchObject({
      kind: "http",
      status: 400,
      detail: "markdown must not be empty",
    });
  });

  it("joins a 422 validation detail array into one message", async () => {
    const fetchImpl = async (): Promise<Response> =>
      new Response(
        JSON.stringify({
          detail: [{ msg: "field required" }, { msg: "not a string" }],
        }),
        { status: 422, headers: { "Content-Type": "application/json" } },
      );

    await expect(
      renderMarkdown("x", {
        baseUrl: "https://api.example.com",
        fetchImpl,
      }),
    ).rejects.toMatchObject({
      kind: "http",
      status: 422,
      detail: "field required; not a string",
    });
  });

  it("reports a non-JSON body as an invalid error", async () => {
    const fetchImpl = async (): Promise<Response> =>
      new Response("<html>not json</html>", {
        status: 200,
        headers: { "Content-Type": "text/html" },
      });

    await expect(
      renderMarkdown("x", {
        baseUrl: "https://api.example.com",
        fetchImpl,
      }),
    ).rejects.toMatchObject({ kind: "invalid" });
  });

  it("reports a body without a string html field as invalid", async () => {
    const fetchImpl = async (): Promise<Response> =>
      new Response(JSON.stringify({ text: "no html" }), { status: 200 });

    await expect(
      renderMarkdown("x", {
        baseUrl: "https://api.example.com",
        fetchImpl,
      }),
    ).rejects.toMatchObject({ kind: "invalid" });
  });

  it("reports a failed fetch as a network error", async () => {
    const fetchImpl = async (): Promise<Response> => {
      throw new TypeError("Failed to fetch");
    };

    await expect(
      renderMarkdown("x", {
        baseUrl: "https://api.example.com",
        fetchImpl,
      }),
    ).rejects.toMatchObject({ kind: "network" });
  });

  it("aborts the request when the timeout elapses", async () => {
    await expect(
      renderMarkdown("x", {
        baseUrl: "https://api.example.com",
        fetchImpl: hangingFetch(),
        timeoutMs: 5,
      }),
    ).rejects.toMatchObject({ kind: "timeout" });
  });

  it("cancels the request when an external signal aborts", async () => {
    const controller = new AbortController();

    const promise = renderMarkdown("x", {
      baseUrl: "https://api.example.com",
      fetchImpl: hangingFetch(),
      signal: controller.signal,
    });
    controller.abort();

    await expect(promise).rejects.toMatchObject({ kind: "aborted" });
  });

  it("rejects immediately when the external signal is already aborted", async () => {
    const controller = new AbortController();
    controller.abort();

    await expect(
      renderMarkdown("x", {
        baseUrl: "https://api.example.com",
        fetchImpl: hangingFetch(),
        signal: controller.signal,
      }),
    ).rejects.toMatchObject({ kind: "aborted" });
  });

  it("uses a 20 second default timeout", () => {
    expect(DEFAULT_TIMEOUT_MS).toBe(20_000);
  });
});
