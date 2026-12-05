import { loadEnv } from "vite";
import { defineConfig } from "vitest/config";

export default defineConfig(({ command, mode }) => {
  const env = loadEnv(mode, ".", "");
  const base = env.SITE_BASE || (command === "build" ? "/amail_md/" : "/");

  return {
    base,
    build: {
      outDir: "dist",
      emptyOutDir: true,
    },
    test: {
      environment: "node",
      include: ["tests/**/*.test.ts"],
    },
  };
});
