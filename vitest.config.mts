import { fileURLToPath } from "node:url";

import { defineConfig } from "vitest/config";

import { fieldInBrowser } from "./apps/field/preview/browserAliases.mts";

const skipped = ["**/node_modules/**", "**/.next/**", "**/.expo/**"];

/** Needs a server that really runs. Without one it is left out, so that nothing counts as skipped. */
const needsServer = process.env["FIELD_REAL_SERVER"]
  ? []
  : ["apps/field/src/realServer.test.tsx", "apps/web/features/recipient/realServer.test.ts"];

export default defineConfig({
  test: {
    projects: [
      {
        test: {
          name: "web-and-packages",
          include: ["apps/*/**/*.test.ts", "packages/*/src/**/*.test.ts"],
          exclude: [...skipped, ...needsServer, "apps/field/**"],
          testTimeout: 30_000,
        },
      },
      {
        resolve: fieldInBrowser(fileURLToPath(new URL("apps/field/", import.meta.url))),
        oxc: { jsx: { runtime: "automatic" } },
        define: { __DEV__: "false" },
        test: {
          name: "field",
          include: ["apps/field/**/*.test.{ts,tsx}"],
          exclude: [...skipped, ...needsServer],
          testTimeout: 30_000,
          server: {
            deps: { inline: [/react-native/] },
          },
        },
      },
    ],
  },
});
