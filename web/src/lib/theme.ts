/**
 * Light/dark theme resolution and persistence for the playground shell.
 *
 * The chosen theme is stored under a namespaced key so it cannot collide with
 * other apps on the same origin. The system preference is only a default; an
 * explicit choice wins.
 */

/** Supported application themes. */
export type Theme = "light" | "dark";

/** Namespaced `localStorage` key holding the explicit user choice. */
export const THEME_STORAGE_KEY = "amail-md:theme";

/**
 * Media query that disables non-essential motion.
 *
 * The CSS in `app.css` uses the same expression, so the helper and the style
 * layer cannot drift apart.
 */
export const REDUCED_MOTION_QUERY = "(prefers-reduced-motion: reduce)";

/** Minimal attribute sink used by {@link applyTheme}. */
export interface ThemeRoot {
  /** Set an attribute on the document element. */
  setAttribute(name: string, value: string): void;
}

/** Minimal storage sink used by {@link applyTheme}. */
export interface ThemeStorage {
  /** Persist a key/value pair. */
  setItem(key: string, value: string): void;
}

/**
 * Resolve the initial theme from persisted state and the system preference.
 *
 * @param stored - Raw value read from `localStorage`, or `null`.
 * @param prefersDark - Whether the system currently prefers a dark scheme.
 * @returns A valid theme; defaults to `light` when nothing is known.
 */
export function resolveInitialTheme(
  stored: string | null,
  prefersDark: boolean,
): Theme {
  if (stored === "light" || stored === "dark") {
    return stored;
  }

  return prefersDark ? "dark" : "light";
}

/**
 * Apply a theme to the document root and persist the choice.
 *
 * @param theme - Theme to apply.
 * @param root - Attribute sink; defaults to the document element.
 * @param storage - Persistence sink; defaults to `window.localStorage`.
 * @returns The applied theme, for call chaining.
 */
export function applyTheme(
  theme: Theme,
  root: ThemeRoot = document.documentElement,
  storage: ThemeStorage = window.localStorage,
): Theme {
  root.setAttribute("data-theme", theme);
  storage.setItem(THEME_STORAGE_KEY, theme);
  return theme;
}

/**
 * Return the theme produced by toggling the given one.
 *
 * @param theme - Current theme.
 * @returns The opposite theme.
 */
export function nextTheme(theme: Theme): Theme {
  return theme === "light" ? "dark" : "light";
}

/**
 * Accessible name describing what the theme toggle will do.
 *
 * @param theme - Current theme.
 * @returns A label for the toggle button.
 */
export function themeToggleLabel(theme: Theme): string {
  return theme === "light" ? "Switch to dark mode" : "Switch to light mode";
}
