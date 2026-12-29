import { expect, test, vi } from "vitest";

import { retryDelayMs } from "./backoff";
import { TransportError } from "./errors";
import type { FieldCore } from "./fieldCore";
import { unpair } from "./pairing";
import type { DurableStore, SyncTransport } from "./ports";
import type { SyncSettings } from "./syncQueue";
import { CountingRandom, InstantTimer, ScriptedTransport } from "./testing/fakes";
import { GRANT_ID, HOUR, RIGHT_CODE, TestPhone, transfer, WRONG_CODE } from "./testing/phone";
import { FakeServer } from "./testing/server";

vi.mock("@noble/curves/ed25519.js", () => import("./testing/nativeEd25519"));

async function phoneWith(
  count: number,
  transport: SyncTransport,
  change: Partial<SyncSettings> = {},
): Promise<{ phone: TestPhone; core: FieldCore }> {
  const phone = await TestPhone.paired();
  phone.transport = transport;
  phone.settings = { ...phone.settings, sync: { ...phone.settings.sync, ...change } };
  const core = await phone.open();
  for (let n = 1; n <= count; n += 1) await core.record(transfer(`event ${n}`));
  await phone.disk.idle();
  return { phone, core };
}

async function pendingOf(core: FieldCore): Promise<number> {
  await core.status.refresh();
  return core.status.getSnapshot().pendingCount;
}

const sent = (server: { batches: FakeServer["batches"] }) =>
  server.batches.map(({ events }) => events.map(({ sequence }) => sequence));

test("a day of events goes up in order, in batches", async () => {
  const server = new FakeServer();
  const { core } = await phoneWith(5, server, { batchSize: 2 });
  expect(await pendingOf(core)).toBe(5);
  expect((await core.sync()).outcome).toBe("IN_SYNC");
  expect(sent(server)).toEqual([[1, 2], [3, 4], [5]]);
  expect(await pendingOf(core)).toBe(0);
  expect((await core.sync()).outcome).toBe("IN_SYNC");
  expect(server.batches).toHaveLength(3);
});

test("a lost answer is followed by the same events, and the server keeps one of each", async () => {
  const server = new FakeServer();
  const flaky = new ScriptedTransport(
    async (batch) => {
      await server.exchange(batch);
      throw new TransportError("NO_ANSWER");
    },
    (batch) => server.exchange(batch),
  );
  const { core } = await phoneWith(3, flaky);
  expect((await core.sync()).outcome).toBe("IN_SYNC");
  const [first, second] = flaky.batches;
  expect(second?.events).toEqual(first?.events);
  expect(second?.batch_id).not.toBe(first?.batch_id);
  expect(server.events.size).toBe(3);
  expect(server.conflicting).toEqual([]);
});

test("answers that are late, repeated, foreign or malformed drop nothing", async () => {
  const server = new FakeServer();
  const body = (await server.exchange({ batch_id: "x", device_id: "x", sent_at_ms: 0, events: [] }))
    .body as object;
  const wrong = [
    { ...body, batch_id: "an earlier batch", acknowledged_through: 3 },
    null,
    "ok",
    { acknowledged_through: 3 },
    { ...body, acknowledged_through: -1 },
  ];
  const transport = new ScriptedTransport(
    ...wrong.map((value) => () => ({ body: value, serverTimeMs: 1 })),
    (batch) => ({
      body: { ...body, batch_id: batch.batch_id, device_id: "another", acknowledged_through: 3 },
      serverTimeMs: 1,
    }),
    (batch) => server.exchange(batch),
  );
  const { core } = await phoneWith(3, transport);
  expect((await core.sync()).outcome).toBe("IN_SYNC");
  expect(transport.batches).toHaveLength(7);
  expect(sent(transport).every((sequences) => sequences.join() === "1,2,3")).toBe(true);
  expect(core.status.getSnapshot().stopped).toBeNull();
});

test("the same acknowledgement twice, then a lower one, only makes the phone send again", async () => {
  const server = new FakeServer();
  const { core } = await phoneWith(4, server);
  await core.sync();
  await core.record(transfer("event 5"));
  server.events.delete(3);
  server.events.delete(4);
  expect((await core.sync()).outcome).toBe("IN_SYNC");
  expect(sent(server)).toEqual([[1, 2, 3, 4], [5], [3, 4, 5]]);
  expect(server.through).toBe(5);
});

test("a server that takes nothing is asked a limited number of times", async () => {
  const server = new FakeServer();
  const deaf = new ScriptedTransport((batch) => server.answer(batch, 0));
  const { core } = await phoneWith(2, deaf);
  expect((await core.sync()).outcome).toBe("NO_PROGRESS");
  expect(deaf.batches).toHaveLength(7);
  expect(await pendingOf(core)).toBe(2);
});

test("retries back off with jitter, listen to the server and stop at the budget", async () => {
  const transport = new ScriptedTransport(
    () => Promise.reject(new TransportError("BUSY", 90_000)),
    () => Promise.reject(new TransportError("NO_ANSWER")),
  );
  const { phone, core } = await phoneWith(1, transport);
  expect((await core.sync()).outcome).toBe("NO_ANSWER");
  expect(transport.batches).toHaveLength(7);
  const { waits } = phone.timer;
  expect(waits).toHaveLength(6);
  expect(waits[0]).toBe(90_000);
  waits.slice(1).forEach((wait, index) => {
    expect(wait).toBeLessThanOrEqual(Math.min(120_000, 2_000 * 2 ** (index + 1)));
  });
  expect(new Set(waits).size).toBeGreaterThan(3);
});

test("the delay stays under a ceiling that doubles up to the cap", () => {
  const policy = { baseMs: 1_000, capMs: 5_000, maxRetries: 9 };
  const most = { bytes: (count: number) => new Uint8Array(count).fill(255) };
  const least = { bytes: (count: number) => new Uint8Array(count) };
  const ceilings = [1, 2, 3, 4, 50].map((failures) => retryDelayMs(policy, failures, most));
  expect(ceilings).toEqual([999, 1_999, 3_999, 4_999, 4_999]);
  expect(retryDelayMs(policy, 4, least)).toBe(0);
  expect(retryDelayMs(policy, 1, new CountingRandom())).toBeLessThan(1_000);
});

test("a refusal is shown and not retried, and nothing is dropped", async () => {
  const transport = new ScriptedTransport(() => Promise.reject(new TransportError("REFUSED")));
  const { core } = await phoneWith(2, transport);
  expect((await core.sync()).outcome).toBe("REFUSED");
  expect(transport.batches).toHaveLength(1);
  expect(await pendingOf(core)).toBe(2);
  expect(core.status.getSnapshot().lastSync?.outcome).toBe("REFUSED");
});

test("a server that never answers is given up on and the request is aborted", async () => {
  const signals: AbortSignal[] = [];
  const silent: SyncTransport = {
    exchange: (_, signal) => {
      signals.push(signal);
      return new Promise(() => undefined);
    },
  };
  const { phone } = await phoneWith(1, silent);
  Object.assign(phone, { timer: new InstantTimer() });
  const core = await phone.open();
  expect((await core.sync()).outcome).toBe("NO_ANSWER");
  expect(signals).toHaveLength(7);
  expect(signals.every(({ aborted }) => aborted)).toBe(true);
});

test("a call during a run joins it and what was written meanwhile still goes up", async () => {
  const server = new FakeServer();
  let core: FieldCore | null = null;
  let joined: Promise<unknown> | null = null;
  const transport = new ScriptedTransport(
    async (batch) => {
      await core?.record(transfer("meanwhile"));
      joined = core?.sync() ?? null;
      return server.exchange(batch);
    },
    (batch) => server.exchange(batch),
  );
  ({ core } = await phoneWith(1, transport));
  const report = await core.sync();
  expect(await joined).toEqual(report);
  expect(server.events.size).toBe(2);
  expect(server.batches).toHaveLength(2);
});

test("two instances that sync at once do no harm", async () => {
  const server = new FakeServer();
  const { phone, core } = await phoneWith(6, server, { batchSize: 2 });
  const other = await phone.open();
  const reports = await Promise.all([core.sync(), other.sync()]);
  expect(reports.map(({ outcome }) => outcome)).toEqual(["IN_SYNC", "IN_SYNC"]);
  expect(server.events.size).toBe(6);
  expect(server.conflicting).toEqual([]);
});

test("another instance that empties the queue in between is not taken for damage", async () => {
  const server = new FakeServer();
  const { phone } = await phoneWith(2, server);
  const other = await phone.open();
  const { store } = phone;
  let interrupt = false;
  const interrupted: DurableStore = {
    transaction: async (work) => {
      const result = await store.transaction(work);
      if (interrupt) {
        interrupt = false;
        await other.sync();
      }
      return result;
    },
  };
  const core = await phone.open(interrupted);
  interrupt = true;
  expect((await core.sync()).outcome).toBe("IN_SYNC");
  expect(server.conflicting).toEqual([]);
});

test("a suspended phone records and sends, but checks no codes until it is active", async () => {
  const server = new FakeServer();
  const { phone, core } = await phoneWith(1, server);
  await core.grants.accept(await phone.grantBatch([await phone.grant()]));
  server.status = "SUSPENDED";
  await core.sync();
  const request = { grantId: GRANT_ID, entry: RIGHT_CODE, idempotencyKey: "code" };
  await expect(core.checkCode(request)).rejects.toMatchObject({ code: "DEVICE_NOT_ACTIVE" });
  await core.record(transfer("still in my hands"));
  server.status = "ACTIVE";
  await core.sync();
  expect((await core.checkCode(request)).outcome).toBe("ACCEPTED");
});

test("a revoked phone erases its verifiers, records no more and still sends the rest", async () => {
  const server = new FakeServer();
  const { phone, core } = await phoneWith(4, server, { batchSize: 1 });
  const grant = await phone.grant();
  await core.grants.accept(await phone.grantBatch([grant]));
  server.status = "REVOKED";
  expect((await core.sync()).outcome).toBe("IN_SYNC");
  expect(server.events.size).toBe(4);
  expect([...phone.disk.records.values()].join()).not.toContain(grant.verifier);
  server.status = "ACTIVE";
  const later = await phone.restart();
  await expect(later.record(transfer("late"))).rejects.toMatchObject({ code: "DEVICE_STOPPED" });
  await expect(later.grants.accept(await phone.grantBatch([grant]))).rejects.toMatchObject({
    code: "DEVICE_STOPPED",
  });
  expect((await later.record(transfer("event 1"))).sequence).toBe(1);
  expect(later.status.getSnapshot()).toMatchObject({ deviceStatus: "REVOKED", stopped: "REVOKED" });
});

test("a phone restored from a copy stops when the server knows more", async () => {
  const server = new FakeServer();
  const { phone, core } = await phoneWith(2, server);
  const copy = phone.cloned();
  copy.transport = server;
  await core.record(transfer("event 3"));
  await core.record(transfer("event 4"));
  await core.sync();
  const restored = await copy.open();
  expect((await restored.sync()).outcome).toBe("STOPPED");
  await expect(restored.record(transfer("fork"))).rejects.toMatchObject({ code: "DEVICE_STOPPED" });
  expect((await restored.sync()).outcome).toBe("STOPPED");
  expect(await pendingOf(restored)).toBe(2);
});

test("a phone restored from a copy stops when its next event clashes with a held one", async () => {
  const server = new FakeServer();
  const { phone, core } = await phoneWith(2, server);
  await core.sync();
  const copy = phone.cloned();
  copy.transport = server;
  await core.record(transfer("event 3"));
  await core.record(transfer("event 4"));
  await core.sync();
  const restored = await copy.open();
  const grant = await copy.grant();
  await restored.grants.accept(await copy.grantBatch([grant]));
  await restored.record(transfer("fork 3"));
  await restored.record(transfer("fork 4"));
  expect((await restored.sync()).outcome).toBe("STOPPED");
  const asked = server.batches.length;
  expect((await restored.sync()).outcome).toBe("STOPPED");
  expect(server.batches).toHaveLength(asked);
  expect(await pendingOf(restored)).toBe(2);
  expect(restored.status.getSnapshot().stopped).toBe("SERVER_HOLDS_ANOTHER_EVENT");
  await expect(restored.record(transfer("5"))).rejects.toMatchObject({ code: "DEVICE_STOPPED" });
  expect([...copy.disk.records.values()].join()).not.toContain(grant.verifier);
  await expect(unpair(copy.parts)).rejects.toMatchObject({ code: "UNSENT_EVENTS" });
  const kept = (await copy.provenEvents()).map(({ idempotency_key }) => idempotency_key);
  expect(kept).toEqual(["event 1", "event 2", "fork 3", "fork 4"]);
});

test("a clash whose answer was lost is still found, and nothing counts as sent before", async () => {
  const server = new FakeServer();
  const { phone, core } = await phoneWith(1, server);
  await core.sync();
  const copy = phone.cloned();
  for (const n of [2, 3, 4]) await core.record(transfer(`event ${n}`));
  await core.sync();
  const marks: number[] = [];
  let restored: FieldCore | null = null;
  copy.settings = { ...copy.settings, sync: { ...copy.settings.sync, batchSize: 2 } };
  copy.transport = new ScriptedTransport(
    async (batch) => {
      await server.exchange(batch);
      throw new TransportError("NO_ANSWER");
    },
    async (batch) => {
      marks.push(await pendingOf(restored as FieldCore));
      return server.exchange(batch);
    },
  );
  restored = await copy.open();
  for (const n of [2, 3, 4]) await restored.record(transfer(`fork ${n}`));
  expect((await restored.sync()).outcome).toBe("STOPPED");
  expect(sent(server).slice(-2)).toEqual([
    [2, 3],
    [2, 3],
  ]);
  expect(marks).toEqual([3]);
  expect(await pendingOf(restored)).toBe(3);
});

test("the mark never passes the batch that was answered", async () => {
  const server = new FakeServer();
  const { phone, core } = await phoneWith(1, server);
  const copy = phone.cloned();
  for (const n of [2, 3]) await core.record(transfer(`event ${n}`));
  await core.sync();
  let restored: FieldCore | null = null;
  const pending: number[] = [];
  copy.transport = new ScriptedTransport(
    async (batch) => {
      for (const n of [2, 3]) await restored?.record(transfer(`fork ${n}`));
      return server.exchange(batch);
    },
    async (batch) => {
      pending.push(await pendingOf(restored as FieldCore));
      return server.exchange(batch);
    },
  );
  restored = await copy.open();
  expect((await restored.sync()).outcome).toBe("STOPPED");
  expect(pending).toEqual([2]);
  expect(await pendingOf(restored)).toBe(2);
  expect(restored.status.getSnapshot().stopped).toBe("SERVER_HOLDS_ANOTHER_EVENT");
});

test("a late answer from another instance cannot undo a stop", async () => {
  const server = new FakeServer();
  const { phone, core } = await phoneWith(2, server);
  const other = await phone.open();
  phone.transport = new ScriptedTransport();
  const clash = new ScriptedTransport((batch) => ({
    body: { ...(server.answer(batch, 2).body as object), conflict_at: 1 },
    serverTimeMs: null,
  }));
  phone.transport = clash;
  const stopping = await phone.open();
  server.status = "REVOKED";
  const exchange = server.exchange.bind(server);
  server.exchange = async (batch) => {
    const answer = await exchange(batch);
    await stopping.sync();
    return answer;
  };
  expect((await other.sync()).outcome).toBe("STOPPED");
  expect(await pendingOf(core)).toBe(2);
  expect(core.status.getSnapshot().stopped).toBe("SERVER_HOLDS_ANOTHER_EVENT");
});

test("an answer that does not say whether there is a clash is not an answer", async () => {
  const server = new FakeServer();
  const vague = new ScriptedTransport((batch) => {
    const { conflict_at: dropped, ...body } = server.answer(batch, 2).body as {
      conflict_at: unknown;
    };
    void dropped;
    return { body, serverTimeMs: null };
  });
  const { core } = await phoneWith(2, vague);
  expect((await core.sync()).outcome).toBe("NO_ANSWER");
  expect(await pendingOf(core)).toBe(2);
});

test("a wrong clock is reported against server time and cleared when it is right", async () => {
  const server = new FakeServer();
  const { phone, core } = await phoneWith(1, server);
  server.timeMs = phone.clock.now - 2 * HOUR;
  await core.sync();
  await core.status.refresh();
  expect(core.status.getSnapshot().clockOffsetMs).toBe(2 * HOUR);
  phone.clock.now -= 2 * HOUR;
  await core.record(transfer("after"));
  await core.sync();
  await core.status.refresh();
  expect(core.status.getSnapshot().clockOffsetMs).toBeNull();
});

test("retention deletes only old acknowledged events and keeps the chain checkable", async () => {
  const server = new FakeServer();
  const retention = { minKept: 2, maxKept: 4, maxAgeMs: HOUR };
  const { phone, core } = await phoneWith(8, server, { retention });
  await core.sync();
  expect((await phone.provenEvents()).map(({ sequence }) => sequence)).toEqual([5, 6, 7, 8]);
  phone.clock.now += 1_000 * HOUR;
  const aged = await phone.open();
  await aged.record(transfer("event 9"));
  server.timeMs = phone.clock.now;
  await aged.sync();
  expect((await phone.provenEvents()).map(({ sequence }) => sequence)).toEqual([8, 9]);
  expect((await aged.record(transfer("event 10"))).sequence).toBe(10);
});

test("events that never reached the server are kept however old and many they are", async () => {
  const transport = new ScriptedTransport(() => Promise.reject(new TransportError("NO_ANSWER")));
  const retention = { minKept: 0, maxKept: 1, maxAgeMs: 1 };
  const { phone, core } = await phoneWith(6, transport, { retention });
  phone.clock.now += 10_000 * HOUR;
  await core.sync();
  await core.log.forget(retention, phone.clock.now);
  expect(await phone.provenEvents()).toHaveLength(6);
});

test("a server that lost events the phone has deleted is reported", async () => {
  const server = new FakeServer();
  const retention = { minKept: 1, maxKept: 1, maxAgeMs: HOUR };
  const { core } = await phoneWith(4, server, { retention });
  await core.sync();
  server.events.clear();
  await core.record(transfer("event 5"));
  expect((await core.sync()).outcome).toBe("NO_PROGRESS");
  await core.status.refresh();
  expect(core.status.getSnapshot()).toMatchObject({
    serverMissesDeletedEvents: true,
    pendingCount: 2,
  });
});

test("intact events before damage still go up, and the damage is reported", async () => {
  const server = new FakeServer();
  const { phone } = await phoneWith(4, server);
  phone.disk.tamper("events", "3".padStart(16, "0"), () => "{}");
  const core = await phone.open();
  expect((await core.sync()).outcome).toBe("LOG_DAMAGED");
  expect([...server.events.keys()]).toEqual([1, 2]);
  expect(core.status.getSnapshot().log).toMatchObject({ state: "DAMAGED", sequence: 3 });
});

test("a full disk during sync loses nothing", async () => {
  const server = new FakeServer();
  const { phone, core } = await phoneWith(3, server);
  phone.disk.capacity = 1;
  expect((await core.sync()).outcome).toBe("STORAGE_FAILED");
  phone.disk.capacity = Number.POSITIVE_INFINITY;
  expect((await core.sync()).outcome).toBe("IN_SYNC");
  expect(server.events.size).toBe(3);
  expect(await phone.provenEvents()).toHaveLength(3);
});

test("a batch never carries a code or a verifier", async () => {
  const server = new FakeServer();
  const { phone, core } = await phoneWith(1, server);
  const grant = await phone.grant();
  await core.grants.accept(await phone.grantBatch([grant]));
  for (const [entry, idempotencyKey] of [
    [WRONG_CODE, "a"],
    [RIGHT_CODE, "b"],
  ] as const) {
    await core.checkCode({ grantId: GRANT_ID, entry, idempotencyKey });
  }
  await core.sync();
  const wire = JSON.stringify(server.batches);
  expect(wire).not.toContain(RIGHT_CODE.code);
  expect(wire).not.toContain(grant.verifier);
});

test("what is urgent does not wait for the next try, and changes nothing in the order", async () => {
  const PAUSE = 77_000;
  const server = new FakeServer();
  const busyOnce = new ScriptedTransport(
    () => Promise.reject(new TransportError("BUSY", PAUSE)),
    (batch) => server.exchange(batch),
  );
  const { phone } = await phoneWith(2, busyOnce);
  phone.timer.hold.add(PAUSE);
  const core = await phone.open();
  const waiting = core.sync();
  await vi.waitFor(() => expect(busyOnce.batches).toHaveLength(1));
  await core.record(transfer("not safe"));
  const report = await core.sync(true);
  expect([report.outcome, (await waiting).outcome]).toEqual(["IN_SYNC", "IN_SYNC"]);
  expect(sent(server).flat()).toEqual([1, 2, 3]);
});
