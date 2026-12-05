import { docsHref, joinBase, repoHref } from "../lib/paths";

/**
 * Build the one-line site footer with license and secondary links.
 *
 * @param baseUrl - Vite base URL used to resolve the docs and changelog links.
 * @returns The `<footer>` element.
 */
export function createFooter(baseUrl: string): HTMLElement {
  const docs = docsHref(baseUrl);
  const footer = document.createElement("footer");
  footer.className = "site-footer";
  footer.innerHTML = `
    <p>amail-md <span aria-hidden="true">&middot;</span> Apache-2.0</p>
    <nav aria-label="Footer">
      <a href="${docs}">Docs</a>
      <a href="${repoHref()}" target="_blank" rel="noreferrer">GitHub</a>
      <a href="${joinBase(docs, "changelog/")}">Changelog</a>
    </nav>`;
  return footer;
}
