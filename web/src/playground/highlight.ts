/**
 * Dependency-free Markdown highlighter for the editor overlay.
 *
 * The editor draws a transparent `<textarea>` over highlighted source. This
 * module escapes every character before adding markup, so the returned string
 * is safe to assign to `innerHTML` and can never emit a raw tag from user
 * input. It is a highlighter, not a renderer: it colours source tokens with
 * CSS classes instead of producing a document tree.
 */

/** Inline markup class names emitted by {@link highlightMarkdown}. */
const INLINE_CLASSES = {
  bold: "md-bold",
  italic: "md-italic",
  strike: "md-strike",
  code: "md-inline-code",
  link: "md-link",
  url: "md-url",
} as const;

/** Private marker used to protect inline code spans from later passes. */
const PLACEHOLDER = "\u0000";

/** Characters that could start an HTML tag or break an attribute. */
const HTML_ENTITIES: Readonly<Record<string, string>> = {
  "&": "&amp;",
  "<": "&lt;",
  ">": "&gt;",
  '"': "&quot;",
  "'": "&#39;",
};

/**
 * Escape text for safe interpolation into HTML.
 *
 * Ampersands are replaced first so the entities produced for the other
 * characters are not double-escaped.
 *
 * @param value - Raw text.
 * @returns HTML-safe text.
 */
export function escapeHtml(value: string): string {
  return value.replace(/[&<>"']/g, (char) => HTML_ENTITIES[char] ?? char);
}

/**
 * Render the inline constructs of one line as highlighted HTML.
 *
 * @param escaped - Already escaped source line.
 * @returns Safe HTML with inline token spans.
 */
function renderInline(escaped: string): string {
  const codeSpans: string[] = [];
  let text = escaped.replace(/`([^`]+)`/g, (_match, code: string) => {
    codeSpans.push(`<span class="${INLINE_CLASSES.code}">${code}</span>`);
    return `${PLACEHOLDER}${codeSpans.length - 1}${PLACEHOLDER}`;
  });

  text = text.replace(
    /\[([^\]]+)\]\(([^)\s]+)\)/g,
    `<span class="${INLINE_CLASSES.link}">$1</span>` +
      `<span class="${INLINE_CLASSES.url}">($2)</span>`,
  );
  text = text.replace(
    /\*\*([^*]+)\*\*/g,
    `<span class="${INLINE_CLASSES.bold}">$1</span>`,
  );
  text = text.replace(
    /__([^_]+)__/g,
    `<span class="${INLINE_CLASSES.bold}">$1</span>`,
  );
  text = text.replace(
    /~~([^~]+)~~/g,
    `<span class="${INLINE_CLASSES.strike}">$1</span>`,
  );
  text = text.replace(
    /(^|[^*])\*([^*\n]+)\*/g,
    `$1<span class="${INLINE_CLASSES.italic}">$2</span>`,
  );
  text = text.replace(
    /(^|[^\w])_([^_\n]+)_(?!\w)/g,
    `$1<span class="${INLINE_CLASSES.italic}">$2</span>`,
  );

  return text.replace(
    new RegExp(`${PLACEHOLDER}(\\d+)${PLACEHOLDER}`, "g"),
    (_match, index: string) => codeSpans[Number(index)] ?? "",
  );
}

/** Find the index of a closing frontmatter delimiter, or `-1`. */
function frontmatterEnd(lines: readonly string[]): number {
  if (lines[0]?.trim() !== "---") {
    return -1;
  }
  for (let index = 1; index < lines.length; index += 1) {
    if (lines[index]?.trim() === "---") {
      return index;
    }
  }
  return -1;
}

/** Wrap one source line in its block-level highlight span. */
function highlightLine(
  raw: string,
  inFence: boolean,
): { html: string; inFence: boolean } {
  const escaped = escapeHtml(raw);

  if (/^\s*(?:```+|~~~+)/.test(raw)) {
    return {
      html: `<span class="md-fence">${escaped}</span>`,
      inFence: !inFence,
    };
  }

  if (inFence) {
    return {
      html: `<span class="md-code">${escaped}</span>`,
      inFence,
    };
  }

  if (raw.trim() === "") {
    return { html: "", inFence };
  }

  const heading = /^(#{1,6})\s+(.*)$/.exec(raw);
  if (heading) {
    const level = heading[1]?.length ?? 1;
    const marker = escapeHtml(heading[1] ?? "#");
    const content = renderInline(escapeHtml(heading[2] ?? ""));
    return {
      html:
        `<span class="md-heading md-h${level}">` +
        `<span class="md-heading-marker">${marker}</span> ${content}</span>`,
      inFence,
    };
  }

  const list = /^(\s*)([-*+]|\d+\.)(\s+)(.*)$/.exec(raw);
  if (list) {
    const marker = escapeHtml(`${list[1] ?? ""}${list[2] ?? ""}`);
    const spacing = escapeHtml(list[3] ?? "");
    const content = renderInline(escapeHtml(list[4] ?? ""));
    return {
      html:
        `<span class="md-list"><span class="md-list-marker">${marker}</span>` +
        `${spacing}${content}</span>`,
      inFence,
    };
  }

  const quote = /^(\s*)(>+)(\s*)(.*)$/.exec(raw);
  if (quote) {
    const marker = escapeHtml(`${quote[1] ?? ""}${quote[2] ?? ""}`);
    const spacing = escapeHtml(quote[3] ?? "");
    const content = renderInline(escapeHtml(quote[4] ?? ""));
    return {
      html:
        `<span class="md-quote"><span class="md-quote-marker">${marker}</span>` +
        `${spacing}${content}</span>`,
      inFence,
    };
  }

  if (/^\s*\|.*\|\s*$/.test(raw) || /^\s*\|?[\s:|-]+\|[\s:|-]*$/.test(raw)) {
    return { html: `<span class="md-table">${escaped}</span>`, inFence };
  }

  return { html: renderInline(escaped), inFence };
}

/**
 * Highlight a Markdown document as safe HTML.
 *
 * Line breaks in the source are preserved exactly, one highlight span per
 * source line, so the overlay stays aligned with the editor textarea.
 *
 * @param source - Raw Markdown source.
 * @returns Safe HTML containing only highlighter spans.
 */
export function highlightMarkdown(source: string): string {
  const lines = source.split("\n");
  const frontmatterLast = frontmatterEnd(lines);
  let inFence = false;

  return lines
    .map((raw, index) => {
      if (index <= frontmatterLast) {
        const escaped = escapeHtml(raw);
        return `<span class="md-frontmatter">${escaped}</span>`;
      }
      const result = highlightLine(raw, inFence);
      inFence = result.inFence;
      return result.html;
    })
    .join("\n");
}
