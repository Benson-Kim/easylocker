import type { CodeEntry } from "@easylocker/rules";
import { expect, test } from "vitest";

import { CodeDesk } from "./codeDesk";
import { fromHex, signerOf } from "./crypto";
import { createLog, EventLog } from "./eventLog";
import { GrantVault } from "./grantVault";
import { DEFAULT_SETTINGS } from "./settings";
import { SyncQueue } from "./syncQueue";
import { CountingRandom, FakeClock, InstantTimer, ScriptedTransport } from "./testing/fakes";
import { MemoryDisk, MemoryStore } from "./testing/memoryStore";
import { readScenario, SCENARIOS, seeds, seedsOf } from "./testing/simulator";
import type { DeviceEvent } from "./wire/deviceEvent";
import type { GrantBatch } from "./wire/grantBatch";

function entryOf(grantId: unknown): CodeEntry {
  const found = seeds.entries.find(({ grant_id }) => grant_id === grantId);
  if (found === undefined) throw new Error("no such grant in the fixtures");
  const [code, phoneSuffix] = found.entry;
  return { code, phoneSuffix };
}

async function simulatedPhone(deviceId: string) {
  const { signing_seed, mac_seed, platform_seed } = seedsOf(deviceId);
  const signer = signerOf("ed25519", fromHex(signing_seed));
  const store = new MemoryStore(new MemoryDisk());
  const clock = new FakeClock();
  await store.transaction((tx) => createLog(tx, { deviceId, publicKey: signer.publicKey }));
  const log = await EventLog.open({ deviceId, signer, store, clock, random: new CountingRandom() });
  const platform = signerOf("ed25519", fromHex(platform_seed));
  const vault = new GrantVault({ deviceId, platform, store });
  const desk = new CodeDesk({ verifierKey: fromHex(mac_seed), store, clock, log });
  return { log, vault, desk, clock, store };
}

interface Recorded {
  readonly events: Map<number, DeviceEvent>;
  readonly grants: GrantBatch[];
}

function byDevice(name: (typeof SCENARIOS)[number]) {
  const phones = new Map<string, Recorded>();
  const of = (deviceId: string) => {
    const phone: Recorded = phones.get(deviceId) ?? { events: new Map(), grants: [] };
    phones.set(deviceId, phone);
    return phone;
  };
  for (const line of readScenario(name)) {
    if (line.type === "grant_batch") of(line.batch.device_id).grants.push(line.batch);
    if (line.type !== "batch") continue;
    for (const event of line.batch.events) of(event.device_id).events.set(event.sequence, event);
  }
  return phones;
}

const ALTERED: ReadonlySet<string> = new Set(["log-tampered", "sequence-gap", "phone-cloned"]);
const HONEST = SCENARIOS.filter((name) => !ALTERED.has(name));

test.each(HONEST)("the log rebuilds %s byte for byte", async (name) => {
  for (const [deviceId, { events, grants }] of byDevice(name)) {
    const { log, vault, desk, clock } = await simulatedPhone(deviceId);
    const arming = grants.filter(({ revoke }) => revoke.length === 0);
    for (const batch of arming) await vault.accept(batch);
    for (const event of events.values()) {
      clock.now = event.occurred_at_ms;
      const { grant_id: grantId } = event.payload;
      const idempotencyKey = event.idempotency_key;
      const written =
        typeof grantId === "string" && event.kind === "HANDOVER"
          ? (await desk.check({ grantId, entry: entryOf(grantId), idempotencyKey })).event
          : await log.append({ kind: event.kind, payload: event.payload, idempotencyKey });
      expect(written).toEqual(event);
    }
    expect(await log.unacknowledged(1_000)).toEqual([...events.values()]);
  }
});

test("the simulator's answer to a cloned phone stops it and keeps its events", async () => {
  const batches = readScenario("phone-cloned").flatMap((line) =>
    line.type === "batch" ? [line] : [],
  );
  const [shared, , clash] = batches;
  if (shared === undefined || clash === undefined) throw new Error("the scenario has changed");
  const { device_id: deviceId } = clash.batch;
  const { log, vault, clock, store } = await simulatedPhone(deviceId);
  const answers = [shared, clash].map(
    ({ expected_ack }) =>
      ({ batch_id }: { readonly batch_id: string }) => ({
        body: { ...(expected_ack as object), batch_id },
        serverTimeMs: null,
      }),
  );
  const transport = new ScriptedTransport(...answers);
  const queue = new SyncQueue({
    deviceId,
    store,
    log,
    grants: vault,
    transport,
    clock,
    timer: new InstantTimer(new Set([DEFAULT_SETTINGS.sync.answerTimeoutMs])),
    random: new CountingRandom(),
    settings: DEFAULT_SETTINGS.sync,
  });
  const write = async (events: readonly DeviceEvent[]) => {
    for (const { kind, payload, idempotency_key: idempotencyKey, occurred_at_ms } of events) {
      clock.now = occurred_at_ms;
      await log.append({ kind, payload, idempotencyKey });
    }
  };
  await write(shared.batch.events);
  expect((await queue.sync()).outcome).toBe("IN_SYNC");
  await write(clash.batch.events);
  expect((await queue.sync()).outcome).toBe("STOPPED");
  expect(transport.batches.at(-1)?.events).toEqual(clash.batch.events);
  expect(await log.unacknowledged(10)).toEqual(clash.batch.events);
});
