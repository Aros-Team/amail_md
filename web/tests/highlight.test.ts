import { describe, expect, it } from "vitest";

import { escapeHtml, highlightMarkdown } from "../src/playground/highlight";

describe("escapeHtml", () => {
  it("escapes angle brackets, ampersands and both quote styles", () => {
    expect(escapeHtml(`<script>alert("x")</script> & 'a'`)).toBe(
      "&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt; &amp; &#39;a&#39;",
    );
  });

  it("escapes the ampersand before the entities it produces", () => {
    expect(escapeHtml("a & b < c")).toBe("a &amp; b &lt; c");
  });
});

describe("highlightMarkdown escaping", () => {
  it("never emits a raw script tag", () => {
    const output = highlightMarkdown("# Hello\n\n<script>alert(1)</script>\n");

    expect(output).not.toContain("<script>");
    expect(output).toContain("&lt;script&gt;alert(1)&lt;/script&gt;");
  });

  it("escapes quotes and ampersands inside prose", () => {
    const output = highlightMarkdown(`Tom & "Jerry" don't`);

    expect(output).toBe("Tom &amp; &quot;Jerry&quot; don&#39;t");
  });
});

describe("highlightMarkdown blocks", () => {
  it("highlights YAML frontmatter, including both delimiters", () => {
    const output = highlightMarkdown("---\naccent: #0F766E\n---");

    expect(output).toBe(
      '<span class="md-frontmatter">---</span>\n' +
        '<span class="md-frontmatter">accent: #0F766E</span>\n' +
        '<span class="md-frontmatter">---</span>',
    );
  });

  it("highlights headings by level", () => {
    expect(highlightMarkdown("# Title")).toBe(
      '<span class="md-heading md-h1"><span class="md-heading-marker">#</span> Title</span>',
    );
    expect(highlightMarkdown("## Sub")).toBe(
      '<span class="md-heading md-h2"><span class="md-heading-marker">##</span> Sub</span>',
    );
  });

  it("highlights fenced code and does not apply inline markup inside it", () => {
    const output = highlightMarkdown("```js\nconst x = 1 < 2; **raw**\n```");

    expect(output).toBe(
      '<span class="md-fence">```js</span>\n' +
        '<span class="md-code">const x = 1 &lt; 2; **raw**</span>\n' +
        '<span class="md-fence">```</span>',
    );
    expect(output).not.toContain('class="md-bold"');
  });

  it("highlights list markers for unordered and ordered lists", () => {
    expect(highlightMarkdown("- one")).toBe(
      '<span class="md-list"><span class="md-list-marker">-</span> one</span>',
    );
    expect(highlightMarkdown("1. two")).toBe(
      '<span class="md-list"><span class="md-list-marker">1.</span> two</span>',
    );
  });

  it("highlights blockquotes", () => {
    expect(highlightMarkdown("> quote")).toBe(
      '<span class="md-quote"><span class="md-quote-marker">&gt;</span> quote</span>',
    );
  });

  it("marks table rows separately from prose", () => {
    expect(highlightMarkdown("| a | b |")).toBe(
      '<span class="md-table">| a | b |</span>',
    );
    expect(highlightMarkdown("| --- | --- |")).toBe(
      '<span class="md-table">| --- | --- |</span>',
    );
  });

  it("preserves the source line count", () => {
    const source = "---\na: b\n---\n\n# Title\n\n- one\n- two\n";
    const output = highlightMarkdown(source);

    expect(output.split("\n")).toHaveLength(source.split("\n").length);
  });
});

describe("highlightMarkdown inline", () => {
  it("highlights inline code and escapes its content", () => {
    expect(highlightMarkdown("Use `a<b` now")).toBe(
      'Use <span class="md-inline-code">a&lt;b</span> now',
    );
  });

  it("highlights bold with double stars and double underscores", () => {
    expect(highlightMarkdown("**bold**")).toBe(
      '<span class="md-bold">bold</span>',
    );
    expect(highlightMarkdown("__bold__")).toBe(
      '<span class="md-bold">bold</span>',
    );
  });

  it("highlights italic with stars and underscores", () => {
    expect(highlightMarkdown("*soft*")).toBe(
      '<span class="md-italic">soft</span>',
    );
    expect(highlightMarkdown("_soft_")).toBe(
      '<span class="md-italic">soft</span>',
    );
  });

  it("highlights strikethrough", () => {
    expect(highlightMarkdown("~~gone~~")).toBe(
      '<span class="md-strike">gone</span>',
    );
  });

  it("highlights links and their target without emitting an anchor", () => {
    const output = highlightMarkdown("[docs](https://x.dev)");

    expect(output).toBe(
      '<span class="md-link">docs</span>' +
        '<span class="md-url">(https://x.dev)</span>',
    );
    expect(output).not.toContain("<a ");
  });
});
