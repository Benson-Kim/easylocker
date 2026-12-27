import { fileURLToPath } from "node:url";

import { defineConfig } from "vite";

import { fieldInBrowser } from "./browserAliases.mts";

const app = fileURLToPath(new URL("..", import.meta.url));

export default defineConfig({
  root: fileURLToPath(new URL(".", import.meta.url)),
  resolve: fieldInBrowser(app),
  oxc: { jsx: { runtime: "automatic", development: false } },
  define: { __DEV__: "false", "process.env.NODE_ENV": '"production"', global: "globalThis" },
  build: { outDir: fileURLToPath(new URL("../dist/preview", import.meta.url)), emptyOutDir: true },
  server: {
    host: "localhost",
    fs: { allow: [fileURLToPath(new URL("../../..", import.meta.url))] },
  },
});
