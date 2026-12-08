import { fileURLToPath } from "node:url";
import { loadEnv } from "vite";
import { defineConfig } from "vitest/config";

export default defineConfig(({ command, mode }) => {
  const env = loadEnv(mode, ".", "");
  const base = env.SITE_BASE || (command === "build" ? "/amail_md/" : "/");

  return {
    base,
    build: {
      outDir: "../site",
      emptyOutDir: true,
      rollupOptions: {
        input: {
          playground: fileURLToPath(new URL("./index.html", import.meta.url)),
          templates: fileURLToPath(
            new URL("./templates/index.html", import.meta.url),
          ),
        },
      },
    },
    test: {
      environment: "node",
      include: ["tests/**/*.test.ts", "tests/**/*.test.mjs"],
    },
  };
});
