import "./styles/tokens.css";
import "./styles/app.css";

import { apiBaseFromEnv } from "./api/client";
import { samples } from "./data/samples";
import { createLiveRenderHandler } from "./lib/live";
import { nextTheme, type Theme } from "./lib/theme";
import { mountPlayground } from "./playground/playground";
import { createFooter } from "./shell/footer";
import { createHero } from "./shell/hero";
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
 * Create the main content landmark where the playground mounts.
 *
 * @returns The empty workspace root; {@link mountPlayground} replaces its
 * children with the toolbar, editor and preview.
 */
function createPlaygroundMount(): HTMLElement {
  const main = document.createElement("main");
  main.id = "playground";
  main.className = "workspace";
  main.setAttribute("aria-label", "Playground");
  return main;
}

const app = document.querySelector<HTMLElement>("#app");

if (app) {
  app.append(
    createNav({
      baseUrl,
      theme,
      active: "playground",
      onToggleTheme: () => {
        theme = nextTheme(theme);
        persistTheme(theme);
        syncThemeToggle(theme);
      },
    }),
  );
  app.append(createHero({ baseUrl }));
  const playground = createPlaygroundMount();
  app.append(playground);
  const requestedTemplate = new URLSearchParams(window.location.search).get(
    "template",
  );
  mountPlayground(playground, {
    samples,
    initialSampleId: requestedTemplate ?? undefined,
    onRender: createLiveRenderHandler(
      apiBaseFromEnv(import.meta.env.VITE_PLAYGROUND_API_BASE),
    ),
  });
  app.append(createFooter(baseUrl));
  syncThemeToggle(theme);
}
