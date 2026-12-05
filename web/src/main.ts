import "./styles/tokens.css";
import "./styles/app.css";

import { apiBaseFromEnv } from "./api/client";
import { samples } from "./data/samples";
import { createLiveRenderHandler } from "./lib/live";
import { THEME_STORAGE_KEY, applyTheme, nextTheme, resolveInitialTheme, themeToggleLabel, type Theme } from "./lib/theme";
import { mountPlayground } from "./playground/playground";
import { createFooter } from "./shell/footer";
import { createHero } from "./shell/hero";
import { createNav } from "./shell/nav";

const baseUrl = import.meta.env.BASE_URL;
const root = document.documentElement;

/**
 * Read the persisted theme without assuming storage is available.
 *
 * @returns The raw stored value, or `null` when storage is blocked.
 */
function readStoredTheme(): string | null {
  try {
    return window.localStorage.getItem(THEME_STORAGE_KEY);
  } catch {
    return null;
  }
}

/**
 * Report whether the operating system currently prefers a dark scheme.
 *
 * @returns `true` when `prefers-color-scheme: dark` matches.
 */
function systemPrefersDark(): boolean {
  return window.matchMedia("(prefers-color-scheme: dark)").matches;
}

let theme: Theme = resolveInitialTheme(readStoredTheme(), systemPrefersDark());
root.setAttribute("data-theme", theme);

/**
 * Apply a theme and persist it, degrading to a visual-only change when the
 * browser blocks storage (private mode, embedded contexts).
 *
 * @param next - Theme to apply.
 */
function persistTheme(next: Theme): void {
  try {
    applyTheme(next, root, window.localStorage);
  } catch {
    root.setAttribute("data-theme", next);
  }
}

/**
 * Keep the toggle's accessible name in sync with the applied theme.
 */
function syncThemeToggle(): void {
  const toggle = document.querySelector<HTMLButtonElement>(".theme-toggle");
  if (!toggle) {
    return;
  }

  const label = themeToggleLabel(theme);
  toggle.setAttribute("aria-label", label);
  toggle.title = label;
}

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
      onToggleTheme: () => {
        theme = nextTheme(theme);
        persistTheme(theme);
        syncThemeToggle();
      },
    }),
  );
  app.append(createHero({ baseUrl }));
  const playground = createPlaygroundMount();
  app.append(playground);
  mountPlayground(playground, {
    samples,
    onRender: createLiveRenderHandler(
      apiBaseFromEnv(import.meta.env.VITE_PLAYGROUND_API_BASE),
    ),
  });
  app.append(createFooter(baseUrl));
  syncThemeToggle();
}
