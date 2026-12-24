import { expect, test } from "vitest";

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
    headers: async () => ({ Authorization: "test" }),
    fetch: async (input, init) => {
      calls.push([input, init]);
      return respond();
    },
  });
  return { transport, calls };
}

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
    body: JSON.stringify(batch),
    headers: { Authorization: "test", "Idempotency-Key": "b-1" },
  });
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

test("plain HTTP is refused", () => {
  const options = { headers: async () => ({}), fetch };
  expect(() => httpSyncTransport({ url: "http://sync.test", ...options })).toThrow("HTTPS");
});

test("the timer ends early when it is aborted", async () => {
  await systemTimer.wait(1);
  const patience = new AbortController();
  const waiting = systemTimer.wait(3_600_000, patience.signal);
  patience.abort();
  await waiting;
  await systemTimer.wait(3_600_000, patience.signal);
});
