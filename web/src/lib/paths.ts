/**
 * URL helpers for the playground shell.
 *
 * The site is published under a Vite base (for example `/amail_md/` in
 * production and `/` during local development), so every internal link is
 * derived from that base instead of being hard-coded with a leading slash.
 */

/** Public GitHub repository for the project. */
const REPO_URL = "https://github.com/Aros-Team/amail_md";

/**
 * Join a site base and a relative path with exactly one separator.
 *
 * A trailing slash on the base and a leading slash on the path are both
 * optional. The result always starts with `/` and keeps the path's trailing
 * slash when one was provided.
 *
 * @param base - Site base such as `/amail_md/` or `/`.
 * @param path - Relative path such as `docs/` or `/assets/app.js`.
 * @returns The joined absolute site path.
 */
export function joinBase(base: string, path: string): string {
  const cleanBase = base.replace(/\/+$/, "");
  const cleanPath = path.replace(/^\/+/, "").replace(/\/{2,}/g, "/");

  if (cleanPath === "") {
    return cleanBase === "" ? "/" : `${cleanBase}/`;
  }

  return `${cleanBase}/${cleanPath}`;
}

/**
 * Resolve the documentation entry point for the current site base.
 *
 * @param baseUrl - Vite base URL; defaults to the injected `BASE_URL`.
 * @returns `/amail_md/docs/` under the Pages base, `/docs/` in development.
 */
export function docsHref(baseUrl: string = import.meta.env.BASE_URL): string {
  return joinBase(baseUrl, "docs/");
}

/**
 * Resolve the playground home, optionally selecting one template.
 *
 * @param baseUrl - Vite base URL; defaults to the injected `BASE_URL`.
 * @param sampleId - Template id to load in the editor.
 * @returns `/amail_md/` or `/amail_md/?template=<id>`.
 */
export function playgroundHref(
  baseUrl: string = import.meta.env.BASE_URL,
  sampleId?: string,
): string {
  const home = joinBase(baseUrl, "");
  return sampleId === undefined || sampleId === ""
    ? home
    : `${home}?template=${encodeURIComponent(sampleId)}`;
}

/**
 * Resolve the templates gallery page.
 *
 * @param baseUrl - Vite base URL; defaults to the injected `BASE_URL`.
 * @returns `/amail_md/templates/` under the Pages base, `/templates/` in dev.
 */
export function templatesHref(baseUrl: string = import.meta.env.BASE_URL): string {
  return joinBase(baseUrl, "templates/");
}

/**
 * Canonical GitHub repository URL used by the navigation and hero links.
 *
 * @returns The public repository URL.
 */
export function repoHref(): string {
  return REPO_URL;
}
