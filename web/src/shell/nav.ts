import { docsHref, joinBase, repoHref, templatesHref } from "../lib/paths";
import { themeToggleLabel, type Theme } from "../lib/theme";

/** Pages that can be marked as current in the header. */
export type NavPage = "playground" | "templates";

/** Options accepted by {@link createNav}. */
export interface NavOptions {
  /** Vite base URL used to resolve internal links. */
  baseUrl: string;
  /** Theme currently applied, used for the toggle's accessible name. */
  theme: Theme;
  /** Page to mark with `aria-current="page"`. */
  active?: NavPage;
  /** Called when the theme toggle is activated. */
  onToggleTheme: () => void;
}

const ENVELOPE_ICON = `
  <svg class="brand__icon" width="22" height="22" viewBox="0 0 24 24"
       fill="none" stroke="currentColor" stroke-width="1.8"
       stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <rect x="3" y="5" width="18" height="14" rx="2" />
    <path d="m3.5 7 8.5 6 8.5-6" />
  </svg>`;

const EXTERNAL_ICON = `
  <svg width="12" height="12" viewBox="0 0 16 16" fill="none"
       stroke="currentColor" stroke-width="1.6" stroke-linecap="round"
       stroke-linejoin="round" aria-hidden="true">
    <path d="M6 3h7v7" />
    <path d="m13 3-8 8" />
  </svg>`;

const MOON_ICON = `
  <svg class="theme-toggle__icon theme-toggle__icon--moon" viewBox="0 0 24 24"
       fill="none" stroke="currentColor" stroke-width="1.8"
       stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M21 12.8A8.5 8.5 0 1 1 11.2 3a6.6 6.6 0 0 0 9.8 9.8Z" />
  </svg>`;

const SUN_ICON = `
  <svg class="theme-toggle__icon theme-toggle__icon--sun" viewBox="0 0 24 24"
       fill="none" stroke="currentColor" stroke-width="1.8"
       stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <circle cx="12" cy="12" r="4" />
    <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4
             M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
  </svg>`;

/**
 * Build the slim site header with wordmark, primary links and theme toggle.
 *
 * @param options - Base URL, current theme and toggle handler.
 * @returns The `<header>` element to append to the shell.
 */
export function createNav(options: NavOptions): HTMLElement {
  const home = joinBase(options.baseUrl, "");
  const templates = templatesHref(options.baseUrl);
  const docs = docsHref(options.baseUrl);
  const repo = repoHref();
  const label = themeToggleLabel(options.theme);
  const current = (page: NavPage): string =>
    options.active === page ? ' aria-current="page"' : "";

  const header = document.createElement("header");
  header.className = "site-header";
  header.innerHTML = `
    <nav class="nav" aria-label="Primary">
      <a class="brand" href="${home}" aria-label="amail-md home">
        <span class="brand__mark">${ENVELOPE_ICON}</span>
        <span class="brand__name">amail-md</span>
      </a>

      <ul class="nav__links">
        <li>
          <a class="nav__link" href="${home}"${current("playground")}>Playground</a>
        </li>
        <li>
          <a class="nav__link" href="${templates}"${current("templates")}>Templates</a>
        </li>
        <li><a class="nav__link" href="${docs}">Docs</a></li>
        <li>
          <a class="nav__link" href="${repo}" target="_blank"
             rel="noreferrer">
            GitHub
            ${EXTERNAL_ICON}
          </a>
        </li>
      </ul>

      <div class="nav__actions">
        <button class="theme-toggle" type="button" aria-label="${label}"
                title="${label}">
          ${MOON_ICON}
          ${SUN_ICON}
        </button>
        <a class="button button--solid nav__cta" href="${docs}">Open docs</a>
      </div>
    </nav>`;

  const toggle = header.querySelector<HTMLButtonElement>(".theme-toggle");
  toggle?.addEventListener("click", options.onToggleTheme);

  return header;
}
