/**
 * Browser theme bootstrap shared by the playground and the templates page.
 *
 * Kept next to the shell instead of `lib/theme.ts` because these helpers touch
 * `window`; the pure resolution rules stay in the library module.
 */

import {
  THEME_STORAGE_KEY,
  applyTheme,
  resolveInitialTheme,
  themeToggleLabel,
  type Theme,
} from "../lib/theme";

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

/**
 * Resolve the theme to apply before the first paint.
 *
 * @returns The persisted choice, the system preference, or `light`.
 */
export function initialTheme(): Theme {
  return resolveInitialTheme(readStoredTheme(), systemPrefersDark());
}

/**
 * Apply a theme and persist it, degrading to a visual-only change when the
 * browser blocks storage (private mode, embedded contexts).
 *
 * @param theme - Theme to apply.
 * @param root - Attribute sink; defaults to the document element.
 */
export function persistTheme(
  theme: Theme,
  root: HTMLElement = document.documentElement,
): void {
  try {
    applyTheme(theme, root, window.localStorage);
  } catch {
    root.setAttribute("data-theme", theme);
  }
}

/**
 * Keep the first theme toggle's accessible name in sync with the applied theme.
 *
 * @param theme - Theme currently applied.
 */
export function syncThemeToggle(theme: Theme): void {
  const toggle = document.querySelector<HTMLButtonElement>(".theme-toggle");
  if (!toggle) {
    return;
  }
  const label = themeToggleLabel(theme);
  toggle.setAttribute("aria-label", label);
  toggle.title = label;
}
