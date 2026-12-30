import { spawn } from "node:child_process";
import { readFileSync } from "node:fs";
import { createServer } from "node:net";
import { fileURLToPath } from "node:url";
import { gzipSync } from "node:zlib";

const root = fileURLToPath(new URL("..", import.meta.url));
const { limits } = JSON.parse(
  readFileSync(new URL("pageWeight.json", import.meta.url), "utf8"),
) as { limits: Record<string, number> };
const START_WITHIN_MS = 30_000;
const PAUSE_MS = 200;
const KB = 1024;

const freePort = () =>
  new Promise<number>((resolve, reject) => {
    const server = createServer();
    server.once("error", reject);
    server.listen(0, "127.0.0.1", () => {
      const address = server.address();
      server.close(() => {
        if (typeof address === "object" && address) resolve(address.port);
        else reject(new Error("No free port"));
      });
    });
  });

async function pageAt(url: string): Promise<string> {
  const deadline = Date.now() + START_WITHIN_MS;
  for (;;) {
    try {
      const answer = await fetch(url, { signal: AbortSignal.timeout(START_WITHIN_MS) });
      if (answer.ok) return await answer.text();
      throw new Error(`${url} answered ${answer.status}`);
    } catch (error) {
      if (Date.now() > deadline) throw error;
      await new Promise((resolve) => setTimeout(resolve, PAUSE_MS));
    }
  }
}

/** Everything the page asks for before anyone touches it. */
const filesOf = (html: string) => [
  ...new Set(
    [...html.matchAll(/<(?:script|link)\b[^>]*>/g)]
      // Browsers that can run this site skip the scripts meant for older ones.
      .filter(([tag]) => !/\bnomodule\b/i.test(tag))
      .map(([tag]) => /(?:src|href)="(\/_next\/static\/[^"?]+\.(?:js|css|woff2))/.exec(tag)?.[1])
      .filter((path) => path !== undefined),
  ),
];

async function weightOf(origin: string, path: string) {
  const html = await pageAt(`${origin}${path}`);
  const sizes = { js: 0, all: gzipSync(html).length };
  for (const file of filesOf(html)) {
    const answer = await fetch(`${origin}${file}`, {
      signal: AbortSignal.timeout(START_WITHIN_MS),
    });
    if (!answer.ok) throw new Error(`${file} answered ${answer.status}`);
    const content = Buffer.from(await answer.arrayBuffer());
    const size = file.endsWith(".woff2") ? content.length : gzipSync(content).length;
    sizes.all += size;
    if (file.endsWith(".js")) sizes.js += size;
  }
  return sizes;
}

const port = await freePort();
const next = fileURLToPath(import.meta.resolve("next/dist/bin/next"));
const server = spawn(process.execPath, [next, "start", "-p", String(port), "-H", "127.0.0.1"], {
  cwd: root,
  env: { ...process.env, WEB_DEMO: "on", RECIPIENT_PAGES: "on", PRIVACY_NOTICE: "draft" },
  stdio: ["ignore", "ignore", "inherit"],
});
try {
  let isTooHeavy = false;
  for (const [path, limit] of Object.entries(limits)) {
    const { js, all } = await weightOf(`http://127.0.0.1:${port}`, path);
    const total = Math.round(all / KB);
    const isOver = total > limit;
    isTooHeavy ||= isOver;
    console.log(
      `${isOver ? "TOO HEAVY" : "ok"} ${path}: ${total} KB compressed, ${Math.round(js / KB)} KB of it scripts, limit ${limit} KB`,
    );
  }
  if (isTooHeavy) {
    console.error("A page grew past its limit. Load what it does not need at once later.");
    process.exitCode = 1;
  }
} finally {
  server.kill();
}
