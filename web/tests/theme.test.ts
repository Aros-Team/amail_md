import { describe, expect, it } from "vitest";

import {
  REDUCED_MOTION_QUERY,
  THEME_STORAGE_KEY,
  applyTheme,
  nextTheme,
  resolveInitialTheme,
  themeToggleLabel,
} from "../src/lib/theme";

describe("resolveInitialTheme", () => {
  it("uses a stored light value even when the system prefers dark", () => {
    expect(resolveInitialTheme("light", true)).toBe("light");
  });

  it("uses a stored dark value even when the system prefers light", () => {
    expect(resolveInitialTheme("dark", false)).toBe("dark");
  });

  it("falls back to prefers-color-scheme when nothing is stored", () => {
    expect(resolveInitialTheme(null, true)).toBe("dark");
    expect(resolveInitialTheme(null, false)).toBe("light");
  });

  it("ignores an unknown stored value and uses the system preference", () => {
    expect(resolveInitialTheme("solarized", true)).toBe("dark");
    expect(resolveInitialTheme("", false)).toBe("light");
  });

  it("defaults to light when no preference is available", () => {
    expect(resolveInitialTheme(null, false)).toBe("light");
  });
});

describe("applyTheme", () => {
  it("sets data-theme and persists the choice in a namespaced key", () => {
    const attributes = new Map<string, string>();
    const stored: Array<[string, string]> = [];
    const root = {
      setAttribute(name: string, value: string) {
        attributes.set(name, value);
      },
    };
    const storage = {
      setItem(key: string, value: string) {
        stored.push([key, value]);
      },
    };

    const applied = applyTheme("dark", root, storage);

    expect(applied).toBe("dark");
    expect(attributes.get("data-theme")).toBe("dark");
    expect(THEME_STORAGE_KEY).toBe("amail-md:theme");
    expect(stored).toEqual([["amail-md:theme", "dark"]]);
  });
});

describe("nextTheme", () => {
  it("toggles light to dark and dark to light", () => {
    expect(nextTheme("light")).toBe("dark");
    expect(nextTheme("dark")).toBe("light");
  });
});

describe("themeToggleLabel", () => {
  it("describes the action the toggle performs", () => {
    expect(themeToggleLabel("light")).toBe("Switch to dark mode");
    expect(themeToggleLabel("dark")).toBe("Switch to light mode");
  });
});

describe("reduced motion contract", () => {
  it("exposes the media query used by the CSS", () => {
    expect(REDUCED_MOTION_QUERY).toBe("(prefers-reduced-motion: reduce)");
  });
});
