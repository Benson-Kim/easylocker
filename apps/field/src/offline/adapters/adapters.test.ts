import { expect, test, vi } from "vitest";

import type { EventBatch } from "../wire/batch";
import { httpSyncTransport } from "./httpSyncTransport";
import { systemTimer } from "./system";

const batch: EventBatch = { batch_id: "b-1", device_id: "d-1", sent_at_ms: 1, events: [] };
const url = "https://sync.test/batches";
const { signal } = new AbortController();

function transportFor(respond: () => Response | Promise<Response>) {
  const calls: [unknown, RequestInit | undefined][] = [];
  const transport = httpSyncTransport({
    url,
    sign: async (body) => `signed ${body.length}`,
    fetch: async (input, init) => {
      calls.push([input, init]);
      return respond();
    },
  });
  return { transport, calls };
}

const bytes = new TextEncoder().encode(JSON.stringify(batch));

test("an answer comes back with the server's time", async () => {
  const date = "Mon, 04 Jan 2027 04:00:00 GMT";
  const { transport, calls } = transportFor(() => Response.json({ ok: 1 }, { headers: { date } }));
  expect(await transport.exchange(batch, signal)).toEqual({
    body: { ok: 1 },
    serverTimeMs: Date.parse(date),
  });
  expect(calls).toHaveLength(1);
  expect(calls[0]?.[1]).toMatchObject({
    method: "POST",
    redirect: "error",
    body: bytes,
    headers: { "Device-Signature": `signed ${bytes.length}` },
  });
  expect(calls[0]?.[1]?.headers).not.toHaveProperty("Authorization");
});

test("no usable date means no server time", async () => {
  const { transport } = transportFor(() => Response.json({}));
  expect((await transport.exchange(batch, signal)).serverTimeMs).toBeNull();
});

test.each([
  [401, "REFUSED"],
  [413, "REFUSED"],
  [422, "REFUSED"],
  [408, "NO_ANSWER"],
  [500, "NO_ANSWER"],
  [429, "BUSY"],
  [503, "BUSY"],
])("status %s reads as %s", async (status, failure) => {
  const headers = { "retry-after": "20" };
  const { transport } = transportFor(() => new Response("{}", { status, headers }));
  await expect(transport.exchange(batch, signal)).rejects.toMatchObject({
    failure,
    retryAfterMs: failure === "BUSY" ? 20_000 : 0,
  });
});

test("a broken connection and a body that is not JSON count as no answer", async () => {
  const broken = transportFor(() => Promise.reject(new TypeError("network")));
  const garbled = transportFor(() => new Response("<html>"));
  for (const { transport } of [broken, garbled]) {
    await expect(transport.exchange(batch, signal)).rejects.toMatchObject({ failure: "NO_ANSWER" });
  }
});

test("the bytes that were signed are the bytes that are sent", async () => {
  let signed: Uint8Array | null = null;
  const sent: unknown[] = [];
  const transport = httpSyncTransport({
    url,
    sign: async (body) => {
      signed = body;
      return "s";
    },
    fetch: async (_, init) => {
      sent.push(init?.body);
      return Response.json({});
    },
  });
  await transport.exchange({ ...batch, batch_id: "é" }, signal);
  expect(sent).toHaveLength(1);
  expect(sent[0]).toBe(signed);
});

test("a phone without its key sends nothing and is not tried again", async () => {
  const send = vi.fn<typeof fetch>();
  const transport = httpSyncTransport({ url, sign: async () => null, fetch: send });
  await expect(transport.exchange(batch, signal)).rejects.toMatchObject({ failure: "REFUSED" });
  expect(send).not.toHaveBeenCalled();
});

test("plain HTTP is refused, except on this computer", () => {
  const options = { sign: async () => "s", fetch };
  for (const bad of [
    "http://sync.test/",
    "http://localhost.evil.test/",
    "http://localhost@evil/",
  ]) {
    expect(() => httpSyncTransport({ url: bad, ...options })).toThrow("HTTPS");
  }
  expect(() => httpSyncTransport({ url: "http://localhost:8000/x", ...options })).not.toThrow();
});

test("the timer ends early when it is aborted", async () => {
  await systemTimer.wait(1);
  const patience = new AbortController();
  const waiting = systemTimer.wait(3_600_000, patience.signal);
  patience.abort();
  await waiting;
  await systemTimer.wait(3_600_000, patience.signal);
});
