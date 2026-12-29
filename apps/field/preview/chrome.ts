import { existsSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";

import { type Browser, chromium } from "playwright-core";
import { build } from "vite";

const FOUND = [
  process.env["CHROME_PATH"],
  "/usr/bin/google-chrome",
  "/usr/bin/google-chrome-stable",
  "/usr/bin/chromium",
  "/usr/bin/chromium-browser",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
].find((path) => path !== undefined && existsSync(path));

/** A computer without Chrome cannot measure. The project's own checks have it and must. */
export const cannotMeasure = FOUND === undefined && process.env["CI"] === undefined;

const TYPES: Readonly<Record<string, string>> = {
  ".html": "text/html",
  ".js": "text/javascript",
  ".css": "text/css",
  ".ttf": "font/ttf",
};

export interface Preview {
  readonly browser: Browser;
  readonly address: string;
  readonly close: () => Promise<void>;
}

/** Builds the preview, serves it on this computer only, and opens a browser on it. */
export async function openPreview(outDir: string): Promise<Preview> {
  if (FOUND === undefined) throw new Error("no Chrome here: set CHROME_PATH");
  const configFile = fileURLToPath(new URL("vite.config.mts", import.meta.url));
  await build({ configFile, logLevel: "error", build: { outDir, minify: false } });
  const server = createServer((request, answer) => {
    const { pathname } = new URL(request.url ?? "/", "http://localhost");
    const name = normalize(pathname === "/" ? "/index.html" : pathname);
    readFile(join(outDir, name)).then(
      (bytes) => {
        answer.setHeader("Content-Type", TYPES[extname(name)] ?? "application/octet-stream");
        answer.end(bytes);
      },
      () => answer.writeHead(404).end(),
    );
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  const browser = await chromium.launch({ executablePath: FOUND, args: ["--no-sandbox"] });
  return {
    browser,
    address: `http://127.0.0.1:${(server.address() as AddressInfo).port}/`,
    close: async () => {
      await browser.close();
      await new Promise((resolve) => server.close(resolve));
    },
  };
}
