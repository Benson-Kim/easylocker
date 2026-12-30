import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { type Asked, type Worker, workerScript } from "./worker";

type Listener = (event: object) => void;

let listeners: Map<string, Listener>;
const worker = {
  addEventListener: (type: string, listener: Listener) => void listeners.set(type, listener),
  skipWaiting: vi.fn(async () => undefined),
  clients: { claim: vi.fn(async () => undefined) },
  registration: {
    navigationPreload: { enable: vi.fn(async () => undefined) },
    unregister: vi.fn(async () => true),
  },
} satisfies Record<keyof Worker, unknown>;
const network = vi.fn<typeof fetch>();

const start = (isWanted = true) => {
  listeners = new Map();
  // The browser gets text and runs it, so the test does the same.
  new Function("self", workerScript(isWanted))(worker);
};
const go = async (request: object, preloadResponse?: Promise<Response>) => {
  const respondWith = vi.fn<Asked["respondWith"]>();
  listeners.get("fetch")?.({
    request: { mode: "navigate", method: "GET", ...request },
    preloadResponse: preloadResponse ?? Promise.resolve(undefined),
    respondWith,
  });
  return respondWith.mock.calls[0]?.[0] ?? null;
};
const activate = async () => {
  const work: Promise<unknown>[] = [];
  listeners.get("activate")?.({ waitUntil: (one: Promise<unknown>) => work.push(one) });
  await Promise.all(work);
};
const down = () => Promise.reject(new TypeError("Failed to fetch"));

beforeEach(() => {
  vi.stubGlobal("fetch", network);
  start();
});
afterEach(() => {
  vi.unstubAllGlobals();
  vi.clearAllMocks();
});

describe("when our server cannot be reached", () => {
  test("a page of ours comes in its place, in both languages", async () => {
    network.mockImplementation(down);
    const answer = await go({});
    expect(answer?.status).toBe(503);
    const page = (await answer?.text()) ?? "";
    expect(page).toContain("We could not open this page");
    expect(page).toContain("Hatukuweza kufungua ukurasa huu");
    expect(page).not.toMatch(/(?:src|href)="[^"d]/);
  });

  test("its policy lets in only what the page itself carries", async () => {
    network.mockImplementation(down);
    const [first, second] = [await go({}), await go({})];
    const policy = first?.headers.get("Content-Security-Policy") ?? "";
    const nonce = /style-src 'nonce-([^']+)'/.exec(policy)?.[1] ?? "none";
    expect(policy).toContain("default-src 'none'");
    expect(policy).not.toContain("unsafe");
    expect((await first?.text())?.split(`nonce="${nonce}"`)).toHaveLength(3);
    expect(second?.headers.get("Content-Security-Policy")).not.toBe(policy);
  });

  test("so it does when a gateway answers for it", async () => {
    network.mockResolvedValue(new Response("<h1>Bad gateway</h1>", { status: 502 }));
    expect(await (await go({}))?.text()).toContain("We could not open this page");
  });

  test("an answer that was asked for early is used, and its failure is noticed", async () => {
    const early = new Response("early");
    expect(await go({}, Promise.resolve(early))).toBe(early);
    expect(network).not.toHaveBeenCalled();
    expect((await go({}, down()))?.status).toBe(503);
  });
});

describe("what it leaves alone", () => {
  test.each([200, 303, 404, 500])("a page with status %d", async (status) => {
    const page = new Response(null, { status });
    network.mockResolvedValue(page);
    expect(await go({})).toBe(page);
  });

  test("a page of ours that says our system is unwell", async () => {
    const page = new Response("ours", {
      status: 503,
      headers: { "Content-Security-Policy": "default-src 'none'" },
    });
    network.mockResolvedValue(page);
    expect(await go({})).toBe(page);
  });

  test.each([
    ["a form that was sent", { method: "POST" }],
    ["a call to the API", { mode: "cors" }],
    ["a picture or a script", { mode: "no-cors" }],
  ])("%s", async (_, request) => {
    expect(await go(request)).toBeNull();
    expect(network).not.toHaveBeenCalled();
  });

  test("the phone's storage", () => {
    expect(workerScript(true)).not.toMatch(/caches|indexedDB|localStorage|postMessage/);
  });
});

test("a new one takes over at once", async () => {
  listeners.get("install")?.({});
  await activate();
  expect(worker.skipWaiting).toHaveBeenCalledOnce();
  expect(worker.clients.claim).toHaveBeenCalledOnce();
  expect(worker.registration.navigationPreload.enable).toHaveBeenCalledOnce();
});

test("when it is not wanted any more it stands in for nothing and takes itself away", async () => {
  start(false);
  expect(listeners.has("fetch")).toBe(false);
  listeners.get("install")?.({});
  await activate();
  expect(worker.skipWaiting).toHaveBeenCalledOnce();
  expect(worker.registration.unregister).toHaveBeenCalledOnce();
});
