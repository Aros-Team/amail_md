/**
 * Templates gallery page.
 *
 * The playground keeps a single document; this page owns the curated examples.
 * Every card links back to `/?template=<id>`, so the playground loads the chosen
 * fixture and the URL stays shareable.
 */

import "./styles/tokens.css";
import "./styles/app.css";
import "./styles/templates.css";

import { exampleItems, samples } from "./data/samples";
import { playgroundHref } from "./lib/paths";
import { nextTheme, type Theme } from "./lib/theme";
import { escapeHtml } from "./playground/highlight";
import { createFooter } from "./shell/footer";
import { createNav } from "./shell/nav";
import {
  initialTheme,
  persistTheme,
  syncThemeToggle,
} from "./shell/theme-runtime";

const baseUrl = import.meta.env.BASE_URL;
const root = document.documentElement;

let theme: Theme = initialTheme();
root.setAttribute("data-theme", theme);

/**
 * Build the decorative miniature email shown on a template card.
 *
 * @param accent - Validated hex accent from the sample theme.
 * @param background - Validated hex page background from the sample theme.
 * @param surface - Validated hex content surface from the sample theme.
 * @param text - Validated hex text colour from the sample theme.
 * @returns Markup for the card preview, aria-hidden by the caller.
 */
function cardPreview(
  accent: string,
  background: string,
  surface: string,
  text: string,
): string {
  const line = (opacity: number, extra = ""): string =>
    `<span class="template-card__line${extra}" ` +
    `style="background: color-mix(in srgb, ${text} ${opacity}%, transparent)"></span>`;

  return `
    <span class="template-card__preview" style="background: ${background}">
      <span class="template-card__sheet"
            style="background: ${surface}; border-color: color-mix(in srgb, ${text} 12%, transparent)">
        <span class="template-card__accent" style="background: ${accent}"></span>
        ${line(55, " template-card__line--title")}
        ${line(22)}
        ${line(22)}
        ${line(22, " template-card__line--short")}
        <span class="template-card__button" style="background: ${accent}"></span>
      </span>
    </span>`;
}

const app = document.querySelector<HTMLElement>("#app");

if (app) {
  app.append(
    createNav({
      baseUrl,
      theme,
      active: "templates",
      onToggleTheme: () => {
        theme = nextTheme(theme);
        persistTheme(theme);
        syncThemeToggle(theme);
      },
    }),
  );

  const main = document.createElement("main");
  main.id = "templates";
  main.className = "templates-page";
  main.innerHTML = `
    <header class="templates-intro">
      <p class="eyebrow">Templates</p>
      <h1 class="templates-intro__title">Start from a real email.</h1>
      <p class="templates-intro__subhead">
        Every template below is rendered with amail-md. Open one in the
        playground, edit the Markdown and watch the email-safe HTML update live.
      </p>
    </header>

    <ul class="template-grid">
      ${exampleItems(samples)
        .map(
          (item) => `
        <li>
          <a class="template-card" href="${playgroundHref(baseUrl, item.id)}"
             aria-label="Open the ${escapeHtml(item.label)} template in the playground">
            <span class="template-card__visual" aria-hidden="true">
              ${cardPreview(item.accent, item.background, item.surface, item.text)}
            </span>
            <span class="template-card__body">
              <span class="template-card__heading">
                <span class="template-card__dot" style="background: ${item.accent}"></span>
                <span class="template-card__label">${escapeHtml(item.label)}</span>
              </span>
              <span class="template-card__description">${escapeHtml(item.description)}</span>
              <span class="template-card__action">
                Open in playground <span aria-hidden="true">&rarr;</span>
              </span>
            </span>
          </a>
        </li>`,
        )
        .join("")}
    </ul>`;

  app.append(main);
  app.append(createFooter(baseUrl));
  syncThemeToggle(theme);
}
