import { docsHref, repoHref, templatesHref } from "../lib/paths";

/** Options accepted by {@link createHero}. */
export interface HeroOptions {
  /** Vite base URL used to resolve the docs link. */
  baseUrl: string;
}

const COPY_ICON = `
  <svg class="pip__icon" viewBox="0 0 24 24" fill="none"
       stroke="currentColor" stroke-width="1.8" stroke-linecap="round"
       stroke-linejoin="round" aria-hidden="true">
    <rect x="9" y="9" width="12" height="12" rx="2" />
    <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
  </svg>`;

const EXTERNAL_ICON = `
  <svg width="12" height="12" viewBox="0 0 16 16" fill="none"
       stroke="currentColor" stroke-width="1.6" stroke-linecap="round"
       stroke-linejoin="round" aria-hidden="true">
    <path d="M6 3h7v7" />
    <path d="m13 3-8 8" />
  </svg>`;

/**
 * Build the compact hero with the install pill and primary links.
 *
 * The install pill copies the command to the clipboard and reports the
 * result through a live region instead of moving the user away.
 *
 * @param options - Base URL used to resolve the docs link.
 * @returns The hero `<section>` element.
 */
export function createHero(options: HeroOptions): HTMLElement {
  const installCommand = "pip install amail-md";
  const hero = document.createElement("section");
  hero.className = "hero";
  hero.innerHTML = `
    <div class="hero__content">
      <p class="eyebrow">MARKDOWN -&gt; EMAIL-SAFE HTML</p>
      <h1 class="hero__title">Write Markdown.<br />Ship email HTML.</h1>
      <p class="hero__subhead">
        Deterministic, email-safe HTML from plain Markdown. No Node.js.
      </p>

      <div class="hero__actions">
        <button class="pip" type="button" data-copy="${installCommand}">
          <span class="pip__prompt" aria-hidden="true">$</span>
          <code class="pip__command">${installCommand}</code>
          ${COPY_ICON}
          <span class="sr-only">Copy install command</span>
        </button>
        <a class="button button--solid" href="${docsHref(options.baseUrl)}">
          Read the docs
        </a>
        <a class="button button--outline" href="${templatesHref(options.baseUrl)}">
          Browse templates
        </a>
        <a class="button button--outline" href="${repoHref()}"
           target="_blank" rel="noreferrer">
          GitHub
          ${EXTERNAL_ICON}
        </a>
      </div>

      <p class="hero__status" role="status" aria-live="polite"></p>
    </div>

    <p class="hero__pipeline mono">
      Markdown <span aria-hidden="true">&rarr;</span> comrak
      <span aria-hidden="true">&rarr;</span> MJML
      <span aria-hidden="true">&rarr;</span> mrml
      <span aria-hidden="true">&rarr;</span> HTML
    </p>`;

  const pill = hero.querySelector<HTMLButtonElement>(".pip");
  const status = hero.querySelector<HTMLElement>(".hero__status");

  pill?.addEventListener("click", async () => {
    if (!status) {
      return;
    }

    try {
      if (!navigator.clipboard) {
        throw new Error("Clipboard API unavailable");
      }
      await navigator.clipboard.writeText(installCommand);
      status.textContent = "Copied install command.";
    } catch {
      status.textContent = "Copy failed. Select the command manually.";
    }
  });

  return hero;
}
